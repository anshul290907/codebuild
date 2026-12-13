# Maps GeoPulse satellite names to Copernicus STAC collections.

SATELLITE_COLLECTIONS = {
    "sentinel-1": {
        "name": "Sentinel-1",
        "collections": ["sentinel-1-grd"],
        "data_type": "SAR Radar",
        "uses": [
            "Flood monitoring",
            "Land deformation",
            "Surface change detection"
        ]
    },

    "sentinel-2": {
        "name": "Sentinel-2",
        "collections": ["sentinel-2-l2a"],
        "data_type": "Multispectral Optical",
        "uses": [
            "Vegetation monitoring",
            "Deforestation",
            "Water body mapping",
            "Land use analysis"
        ]
    }
}


def get_satellite_config(satellite: str):
    satellite = satellite.lower().strip()

    if satellite not in SATELLITE_COLLECTIONS:
        raise ValueError(
            f"Satellite '{satellite}' is not supported yet."
        )

    return SATELLITE_COLLECTIONS[satellite]


def get_all_satellites():
    return SATELLITE_COLLECTIONS