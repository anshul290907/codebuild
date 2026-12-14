"""
TerraVision AI - Task 1: Satellite Data Research & Integration
===============================================================

    run_pipeline(bbox, start_date, end_date, module_name) -> data_output/<job_id>/

Output contract (landslide / flood):
    data_output/<job_id>/
        metadata.json   status, dates, sensor, cloud cover, bbox, CRS, grid, warnings
        pre_event.tif   cropped baseline   (EPSG:4326, same pixel grid as post_event/dem)
        post_event.tif  cropped post-event (EPSG:4326)
        dem.tif         Copernicus GLO-30 elevation, metres (EPSG:4326)

Marine writes sst.tif + chlorophyll_a.tif instead (see metadata["files"]).

Conventions (document these for Tasks 2 and 4):
  * [start_date, end_date] is the POST-event window.
    The PRE-event baseline is searched in [start_date - lookback_days, start_date - 1].
  * All rasters of one job share one grid (same width/height/transform), so
    pre/post/dem can be stacked without further resampling.
  * Sentinel-2 bands are stored as raw L2A digital numbers (uint16, nodata=0).
    Since baseline 04.00 (Jan 2022) reflectance = (DN + offset) / scale.
    offset/scale are recorded in metadata.json.
  * Sentinel-1 RTC bands are linear gamma0 power (float32, nodata=-32768).
    Use 10*log10(x) for dB.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import math
import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Sequence

import numpy as np
import rasterio
from affine import Affine
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import reproject
from shapely.geometry import box, shape
from shapely.ops import unary_union

log = logging.getLogger("terravision.data")

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
PC_STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
DST_CRS = "EPSG:4326"

COL_S2 = "sentinel-2-l2a"
COL_S1 = "sentinel-1-rtc"       # terrain-corrected, COG; see README note on coverage
COL_DEM = "cop-dem-glo-30"

S2_BANDS = ["B02", "B03", "B04", "B08"]   # all 10 m -> blue, green, red, NIR
S1_BANDS = ["vv", "vh"]

CLOUD_MAX = 15.0            # eo:cloud_cover must be strictly below this (%)
MIN_COVERAGE = 0.95         # scene(s) must cover >= 95 % of the bbox
DEFAULT_LOOKBACK_DAYS = 90
MAX_PIXELS = 25_000_000     # auto-coarsen the grid above this (memory guard)
MAX_BBOX_DEG2 = 4.0         # reject absurdly large requests (deg^2)

S2_NODATA = 0
S1_NODATA = -32768.0
DEM_NODATA = -9999.0

# module -> behaviour.  "optical_first": S2 if clear, else S1.  "sar_first": always S1.
MODULES = {
    "landslide": {"strategy": "optical_first", "needs_dem": True},
    "flood": {"strategy": "sar_first", "needs_dem": True},
    "marine": {"strategy": "ocean", "needs_dem": False},
    "cyclone": {"strategy": "geostationary", "needs_dem": False},
}

# NASA Earthdata products for marine. VERIFY short names with
# earthaccess.search_datasets(keyword="MODIS Aqua L3 SST") before production.
MARINE_PRODUCTS = {
    "sst": {
        "short_name": "MODIS_AQUA_L3_SST_THERMAL_DAILY_4KM_NIGHTTIME_V2019.0",
        "var_candidates": ["sst", "sea_surface_temperature"],
        "units": "degC",
    },
    "chlorophyll_a": {
        "short_name": "MODISA_L3m_CHL",
        "var_candidates": ["chlor_a"],
        "units": "mg m^-3",
    },
}
MARINE_RES_M = 4000

# GDAL tuning for streaming COGs over HTTP
GDAL_ENV = dict(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
    GDAL_HTTP_MAX_RETRY="5",
    GDAL_HTTP_RETRY_DELAY="2",
    GDAL_HTTP_MULTIPLEX="YES",
    VSI_CACHE="TRUE",
)


class PipelineError(RuntimeError):
    pass


# --------------------------------------------------------------------------- #
# Data structures
# --------------------------------------------------------------------------- #
@dataclass
class Grid:
    bbox: list
    width: int
    height: int
    transform: Affine
    res_m_requested: float
    res_deg: tuple
    coarsened: bool = False


@dataclass
class SceneGroup:
    """One acquisition (all tiles/slices of the same day [+ orbit]) mosaicked together."""
    items: list
    date: dt.date
    datetime: dt.datetime
    coverage: float
    cloud: Optional[float] = None
    orbit: Optional[int] = None
    state: Optional[str] = None


@dataclass
class Context:
    warnings: list = field(default_factory=list)

    def warn(self, msg: str):
        log.warning(msg)
        self.warnings.append(msg)


# --------------------------------------------------------------------------- #
# Input handling / grid
# --------------------------------------------------------------------------- #
def _to_date(d) -> dt.date:
    if isinstance(d, dt.datetime):
        return d.date()
    if isinstance(d, dt.date):
        return d
    return dt.date.fromisoformat(str(d)[:10])


def validate_inputs(bbox, start, end, module_name):
    if module_name not in MODULES:
        raise PipelineError(f"Unknown module '{module_name}'. Choose from {list(MODULES)}")
    if len(bbox) != 4:
        raise PipelineError("bbox must be [min_lon, min_lat, max_lon, max_lat]")
    w, s, e, n = map(float, bbox)
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
        raise PipelineError(f"Invalid bbox {bbox}: expected lon/lat degrees with min < max")
    if (e - w) * (n - s) > MAX_BBOX_DEG2:
        raise PipelineError(f"bbox too large ({(e-w)*(n-s):.2f} deg^2 > {MAX_BBOX_DEG2}); split the request")
    if start > end:
        raise PipelineError("start_date must be <= end_date")
    return [w, s, e, n]


def make_grid(bbox, res_m: float, max_pixels: int = MAX_PIXELS) -> Grid:
    """Exact-bbox EPSG:4326 grid with approximately `res_m` metre pixels."""
    w, s, e, n = bbox
    mid_lat = math.radians((s + n) / 2)
    res_x = res_m / (111_320.0 * max(math.cos(mid_lat), 0.01))
    res_y = res_m / 110_574.0
    width = max(1, math.ceil((e - w) / res_x))
    height = max(1, math.ceil((n - s) / res_y))
    coarsened = False
    if width * height > max_pixels:
        f = math.sqrt(width * height / max_pixels)
        width = max(1, int(width / f))
        height = max(1, int(height / f))
        coarsened = True
    rx, ry = (e - w) / width, (n - s) / height
    return Grid(
        bbox=list(bbox), width=width, height=height,
        transform=Affine(rx, 0, w, 0, -ry, n),
        res_m_requested=res_m, res_deg=(rx, ry), coarsened=coarsened,
    )


# --------------------------------------------------------------------------- #
# Windowed streaming read + reprojection
# --------------------------------------------------------------------------- #
def read_on_grid(href: str, grid: Grid, src_nodata, dst_nodata,
                 resampling=Resampling.bilinear) -> np.ndarray:
    """
    Stream ONLY the pixels needed for `grid` from a (cloud-optimised) raster and
    reproject them to EPSG:4326.  WarpedVRT + a grid-sized read means GDAL fetches
    just the overlapping internal blocks via HTTP range requests - never the full tile.
    """
    with rasterio.open(href) as src:
        sn = src.nodata if src.nodata is not None else src_nodata
        with WarpedVRT(src, crs=DST_CRS, transform=grid.transform,
                       width=grid.width, height=grid.height,
                       resampling=resampling, src_nodata=sn, nodata=dst_nodata) as vrt:
            return vrt.read(1)


def mosaic_on_grid(hrefs: Sequence[str], grid: Grid, src_nodata, dst_nodata,
                   resampling=Resampling.bilinear) -> np.ndarray:
    out = None
    for href in hrefs:
        arr = read_on_grid(href, grid, src_nodata, dst_nodata, resampling)
        if out is None:
            out = arr
        else:
            fill = (out == dst_nodata) & (arr != dst_nodata)
            out[fill] = arr[fill]
    if out is None:
        raise PipelineError("No assets to read")
    return out


def write_geotiff(path: Path, data: np.ndarray, grid: Grid, nodata, descriptions=None):
    if data.ndim == 2:
        data = data[None]
    is_float = np.issubdtype(data.dtype, np.floating)
    profile = dict(
        driver="GTiff", height=grid.height, width=grid.width, count=data.shape[0],
        dtype=data.dtype, crs=DST_CRS, transform=grid.transform, nodata=nodata,
        compress="deflate", predictor=3 if is_float else 2, zlevel=6,
    )
    if min(grid.width, grid.height) >= 256:
        profile.update(tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data)
        for i, d in enumerate(descriptions or [], start=1):
            dst.set_band_description(i, d)


# --------------------------------------------------------------------------- #
# STAC search + scene selection
# --------------------------------------------------------------------------- #
def open_catalog():
    import planetary_computer
    from pystac_client import Client
    return Client.open(PC_STAC_URL, modifier=planetary_computer.sign_inplace)


def search_items(catalog, collection, bbox, win: Optional[tuple], max_items=500):
    kw = {}
    if win:
        kw["datetime"] = f"{win[0].isoformat()}/{win[1].isoformat()}"
    return list(catalog.search(collections=[collection], bbox=bbox,
                               max_items=max_items, **kw).items())


def group_items(items, bbox, by_orbit: bool) -> list:
    target = box(*bbox)
    buckets: dict = {}
    for it in items:
        orbit = it.properties.get("sat:relative_orbit") if by_orbit else None
        state = it.properties.get("sat:orbit_state") if by_orbit else None
        buckets.setdefault((it.datetime.date(), orbit, state), []).append(it)
    groups = []
    for (d, orbit, state), its in buckets.items():
        union = unary_union([shape(i.geometry) for i in its])
        cov = union.intersection(target).area / target.area
        clouds = [i.properties["eo:cloud_cover"] for i in its if "eo:cloud_cover" in i.properties]
        groups.append(SceneGroup(
            items=its, date=d, datetime=min(i.datetime for i in its), coverage=cov,
            cloud=max(clouds) if clouds else None, orbit=orbit, state=state))
    return groups


def select_optical_pair(catalog, bbox, pre_win, post_win, start):
    """Return (pre, post, None) or (None, None, reason)."""
    pre_all = group_items(search_items(catalog, COL_S2, bbox, pre_win), bbox, False)
    post_all = group_items(search_items(catalog, COL_S2, bbox, post_win), bbox, False)

    def clear(gs):
        return [g for g in gs if g.cloud is not None and g.cloud < CLOUD_MAX
                and g.coverage >= MIN_COVERAGE]

    pre_ok, post_ok = clear(pre_all), clear(post_all)
    if pre_ok and post_ok:
        pre = min(pre_ok, key=lambda g: g.cloud + 0.1 * (start - g.date).days)
        post = min(post_ok, key=lambda g: g.cloud + 0.5 * (g.date - start).days)
        return pre, post, None

    def best(gs):
        c = [g.cloud for g in gs if g.cloud is not None]
        return f"{min(c):.0f}%" if c else "no scenes"
    reason = (f"No Sentinel-2 scene < {CLOUD_MAX:.0f}% cloud "
              f"(best pre: {best(pre_all)}, best post: {best(post_all)}; "
              f"clear pre={len(pre_ok)}, clear post={len(post_ok)})")
    return None, None, reason


def select_sar_pair(catalog, bbox, pre_win, post_win, ctx: Context):
    def usable(items):
        return [i for i in items if all(b in i.assets for b in S1_BANDS)]

    pre_all = [g for g in group_items(usable(search_items(catalog, COL_S1, bbox, pre_win)), bbox, True)
               if g.coverage >= MIN_COVERAGE]
    post_all = sorted([g for g in group_items(usable(search_items(catalog, COL_S1, bbox, post_win)), bbox, True)
                       if g.coverage >= MIN_COVERAGE], key=lambda g: g.date)
    if not post_all:
        raise PipelineError(
            f"No Sentinel-1 ({COL_S1}) scenes covering the bbox in the post-event window. "
            "Check PC coverage for this region or widen the window.")
    if not pre_all:
        raise PipelineError("No Sentinel-1 baseline scenes in the lookback window; increase lookback_days.")

    for post in post_all:  # earliest post-event pass that has a same-geometry baseline
        same = [g for g in pre_all if g.orbit == post.orbit and g.state == post.state]
        if same:
            return max(same, key=lambda g: g.date), post
    for post in post_all:  # relax: same direction, different relative orbit
        same = [g for g in pre_all if g.state == post.state]
        if same:
            ctx.warn("SAR pre/post come from different relative orbits (look angle differs); "
                     "change detection will be noisier.")
            return max(same, key=lambda g: g.date), post
    raise PipelineError("No Sentinel-1 pre/post pair with matching orbit direction found.")


# --------------------------------------------------------------------------- #
# Reading a selected scene group
# --------------------------------------------------------------------------- #
def read_group(group: SceneGroup, collection: str, grid: Grid):
    if collection == COL_S2:
        bands, nodata, dtype = S2_BANDS, S2_NODATA, "uint16"
    else:
        bands, nodata, dtype = S1_BANDS, S1_NODATA, "float32"
    layers = []
    for b in bands:
        hrefs = [it.assets[b].href for it in group.items]
        layers.append(mosaic_on_grid(hrefs, grid, nodata, nodata))
    data = np.stack(layers).astype(dtype, copy=False)
    return data, bands, nodata


def scene_meta(group: SceneGroup, collection, bands, nodata, data) -> dict:
    valid = float((data != nodata).all(axis=0).mean() * 100)
    m = {
        "collection": collection,
        "satellite": "Sentinel-2" if collection == COL_S2 else "Sentinel-1",
        "item_ids": [i.id for i in group.items],
        "acquisition_datetime": group.datetime.isoformat(),
        "cloud_cover_pct": group.cloud,
        "bbox_coverage_pct": round(group.coverage * 100, 1),
        "valid_pixel_pct": round(valid, 1),
        "bands": bands,
        "dtype": str(data.dtype),
        "nodata": nodata,
        "relative_orbit": group.orbit,
        "orbit_direction": group.state,
    }
    if collection == COL_S2:
        rb = group.items[0].assets[bands[0]].extra_fields.get("raster:bands", [{}])[0]
        m["reflectance_scale"] = rb.get("scale", 1 / 10000)
        m["reflectance_offset"] = rb.get("offset", 0)
        m["note"] = "reflectance = DN * scale + offset"
    else:
        m["units"] = "linear gamma0 power (RTC); dB = 10*log10(x)"
    return m


# --------------------------------------------------------------------------- #
# Module pipelines
# --------------------------------------------------------------------------- #
def run_land_module(bbox, start, end, module, out_dir, lookback_days, grid_res_m, prefer, ctx):
    cfg = MODULES[module]
    grid = make_grid(bbox, grid_res_m)
    if grid.coarsened:
        ctx.warn(f"Grid auto-coarsened to ~{grid.res_deg[0]*111320:.0f} m to stay under {MAX_PIXELS:,} pixels.")

    pre_win = (start - dt.timedelta(days=lookback_days), start - dt.timedelta(days=1))
    post_win = (start, end)
    catalog = open_catalog()

    strategy = prefer or cfg["strategy"]
    fallback_reason = None
    pre = post = None
    collection = COL_S2
    if strategy == "optical_first":
        pre, post, fallback_reason = select_optical_pair(catalog, bbox, pre_win, post_win, start)
        if pre is None:
            ctx.warn(f"Optical fallback -> Sentinel-1 SAR. {fallback_reason}")
    if pre is None:
        collection = COL_S1
        pre, post = select_sar_pair(catalog, bbox, pre_win, post_win, ctx)

    log.info("Using %s: pre=%s post=%s", collection, pre.date, post.date)
    out = {"files": {}, "sensor_strategy": strategy, "fallback_used": fallback_reason is not None,
           "fallback_reason": fallback_reason}

    for label, grp in (("pre_event", pre), ("post_event", post)):
        data, bands, nodata = read_group(grp, collection, grid)
        write_geotiff(out_dir / f"{label}.tif", data, grid, nodata, bands)
        out[label] = scene_meta(grp, collection, bands, nodata, data)
        out["files"][label] = f"{label}.tif"
        if out[label]["valid_pixel_pct"] < 50:
            ctx.warn(f"{label}: only {out[label]['valid_pixel_pct']}% valid pixels in bbox.")

    if cfg["needs_dem"]:
        items = search_items(catalog, COL_DEM, bbox, None)
        if not items:
            raise PipelineError("No Copernicus DEM tiles found for bbox.")
        dem = mosaic_on_grid([i.assets["data"].href for i in items], grid, None, DEM_NODATA)
        write_geotiff(out_dir / "dem.tif", dem.astype("float32"), grid, DEM_NODATA, ["elevation_m"])
        out["dem"] = {"collection": COL_DEM, "tile_ids": [i.id for i in items], "units": "metres",
                      "nodata": DEM_NODATA, "dtype": "float32",
                      "note": "30 m source bilinearly resampled to the job grid"}
        out["files"]["dem"] = "dem.tif"
    out["grid"] = grid
    return out


def run_marine_module(bbox, start, end, out_dir, ctx):
    import earthaccess
    import xarray as xr

    earthaccess.login(strategy="environment")  # EARTHDATA_USERNAME/PASSWORD or EARTHDATA_TOKEN
    grid = make_grid(bbox, MARINE_RES_M)
    cache = out_dir / "_cache"
    cache.mkdir(exist_ok=True)
    out = {"files": {}, "products": {}}
    w, s, e, n = bbox

    for name, cfg in MARINE_PRODUCTS.items():
        granules = earthaccess.search_data(
            short_name=cfg["short_name"], bounding_box=(w, s, e, n),
            temporal=(start.isoformat(), end.isoformat()), count=60)
        if not granules:
            ctx.warn(f"No granules for {name} ({cfg['short_name']}) in window.")
            continue
        files = earthaccess.download(granules, str(cache))
        layers, used = [], []
        for f in files:
            try:
                ds = xr.open_dataset(f)
            except Exception as exc:  # noqa: BLE001
                ctx.warn(f"Could not open {Path(f).name}: {exc}")
                continue
            var = next((v for v in cfg["var_candidates"] if v in ds), None)
            latn = next((c for c in ("lat", "latitude") if c in ds.coords or c in ds), None)
            lonn = next((c for c in ("lon", "longitude") if c in ds.coords or c in ds), None)
            if not (var and latn and lonn):
                continue
            lat, lon = ds[latn].values, ds[lonn].values
            iy = np.where((lat >= s - 0.2) & (lat <= n + 0.2))[0]
            ix = np.where((lon >= w - 0.2) & (lon <= e + 0.2))[0]
            if iy.size < 2 or ix.size < 2:
                continue
            arr = ds[var].isel({latn: slice(iy.min(), iy.max() + 1),
                                lonn: slice(ix.min(), ix.max() + 1)}).squeeze().values.astype("float32")
            la, lo = lat[iy.min():iy.max() + 1], lon[ix.min():ix.max() + 1]
            if la[0] < la[-1]:
                arr, la = arr[::-1], la[::-1]
            dy, dx = abs(la[0] - la[1]), abs(lo[1] - lo[0])
            src_t = from_origin(lo[0] - dx / 2, la[0] + dy / 2, dx, dy)
            dest = np.full((grid.height, grid.width), np.nan, dtype="float32")
            reproject(arr, dest, src_transform=src_t, src_crs=DST_CRS, src_nodata=np.nan,
                      dst_transform=grid.transform, dst_crs=DST_CRS, dst_nodata=np.nan,
                      resampling=Resampling.nearest)
            layers.append(dest)
            used.append(Path(f).name)
        if not layers:
            ctx.warn(f"{name}: no usable data after cropping.")
            continue
        with np.errstate(all="ignore"):
            comp = np.nanmean(np.stack(layers), axis=0).astype("float32")
        comp[np.isnan(comp)] = DEM_NODATA
        write_geotiff(out_dir / f"{name}.tif", comp, grid, DEM_NODATA, [name])
        out["files"][name] = f"{name}.tif"
        out["products"][name] = {"short_name": cfg["short_name"], "units": cfg["units"],
                                 "granules_used": used, "composite": "nanmean over window",
                                 "nodata": DEM_NODATA, "valid_pixel_pct":
                                 round(float((comp != DEM_NODATA).mean() * 100), 1)}
    if not out["files"]:
        raise PipelineError("Marine: no SST/chlorophyll data retrieved.")
    out["grid"] = grid
    return out


# --------------------------------------------------------------------------- #
# Public entry point
# --------------------------------------------------------------------------- #
def run_pipeline(bbox, start_date, end_date, module_name, job_id: Optional[str] = None,
                 output_root="data_output", lookback_days=DEFAULT_LOOKBACK_DAYS,
                 grid_res_m: float = 10.0, prefer: Optional[str] = None) -> dict:
    """
    prefer: override the module's sensor strategy ("optical_first" | "sar_first").
    Returns the metadata dict (also written to data_output/<job_id>/metadata.json).
    """
    start, end = _to_date(start_date), _to_date(end_date)
    bbox = validate_inputs(bbox, start, end, module_name)
    job_id = job_id or uuid.uuid4().hex[:12]
    out_dir = Path(output_root) / job_id
    out_dir.mkdir(parents=True, exist_ok=True)
    ctx = Context()

    meta = {"job_id": job_id, "module": module_name, "status": "running", "bbox": bbox,
            "crs": DST_CRS, "start_date": start.isoformat(), "end_date": end.isoformat(),
            "lookback_days": lookback_days,
            "created_utc": dt.datetime.now(dt.timezone.utc).isoformat()}
    try:
        with rasterio.Env(**GDAL_ENV):
            strat = MODULES[module_name]["strategy"]
            if strat == "geostationary":
                raise NotImplementedError(
                    "Cyclone module (GOES/INSAT + IBTrACS) is not part of this pipeline yet.")
            if strat == "ocean":
                res = run_marine_module(bbox, start, end, out_dir, ctx)
            else:
                res = run_land_module(bbox, start, end, module_name, out_dir,
                                      lookback_days, grid_res_m, prefer, ctx)
        grid: Grid = res.pop("grid")
        meta.update(res)
        meta["grid"] = {"width": grid.width, "height": grid.height,
                        "pixel_size_deg": list(grid.res_deg),
                        "requested_resolution_m": grid.res_m_requested,
                        "auto_coarsened": grid.coarsened,
                        "transform": list(grid.transform)[:6]}
        meta["status"] = "ok"
    except Exception as exc:  # noqa: BLE001
        meta["status"] = "failed"
        meta["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        meta["warnings"] = ctx.warnings
        (out_dir / "metadata.json").write_text(json.dumps(meta, indent=2, default=str))
        if (out_dir / "_cache").exists():
            import shutil
            shutil.rmtree(out_dir / "_cache", ignore_errors=True)
    return meta


def main():
    p = argparse.ArgumentParser(description="TerraVision AI data pipeline")
    p.add_argument("--bbox", nargs=4, type=float, required=True,
                   metavar=("MIN_LON", "MIN_LAT", "MAX_LON", "MAX_LAT"))
    p.add_argument("--start", required=True, help="post-event window start YYYY-MM-DD")
    p.add_argument("--end", required=True, help="post-event window end YYYY-MM-DD")
    p.add_argument("--module", required=True, choices=list(MODULES))
    p.add_argument("--job-id")
    p.add_argument("--out", default="data_output")
    p.add_argument("--lookback", type=int, default=DEFAULT_LOOKBACK_DAYS)
    p.add_argument("--res", type=float, default=10.0, help="grid resolution in metres")
    p.add_argument("--prefer", choices=["optical_first", "sar_first"])
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    m = run_pipeline(a.bbox, a.start, a.end, a.module, a.job_id, a.out, a.lookback, a.res, a.prefer)
    print(json.dumps({k: m[k] for k in ("job_id", "status", "files", "warnings")}, indent=2))


if __name__ == "__main__":
    main()
