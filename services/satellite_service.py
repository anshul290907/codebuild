import requests
from datetime import datetime, timedelta, timezone

COPERNICUS_STAC_URL = (
    "https://stac.dataspace.copernicus.eu/v1/search"
)


def search_satellite(
    bbox: list,
    collection_id: str,
    satellite_name: str,
    days: int = 7,
    limit: int = 10
):
    """
    Search the Copernicus STAC catalogue for satellite observations.

    bbox format:
    [west, south, east, north]
    """

    # Validate bounding box
    if len(bbox) != 4:
        raise ValueError(
            "Bounding box must contain four coordinates."
        )

    west, south, east, north = bbox

    if not (
        -180 <= west < east <= 180
        and -90 <= south < north <= 90
    ):
        raise ValueError("Invalid geographical bounding box.")

    # Validate date range and result limit
    if not 1 <= days <= 90:
        raise ValueError("Days must be between 1 and 90.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    # Calculate date range
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days)

    # Prepare STAC search request
    payload = {
        "collections": [collection_id],
        "bbox": bbox,
        "datetime": (
            f"{start_date.isoformat()}/"
            f"{end_date.isoformat()}"
        ),
        "limit": limit
    }

    response = requests.post(
        COPERNICUS_STAC_URL,
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    data = response.json()

    observations = []

    # Extract satellite observations
    for item in data.get("features", []):

        properties = item.get("properties", {})

        observations.append({
            "id": item.get("id"),
            "collection": item.get("collection"),
            "satellite": satellite_name,
            "date": properties.get("datetime"),
            "platform": properties.get("platform"),
            "instrument": properties.get("instruments"),
            "instrument_mode": properties.get(
                "sar:instrument_mode"
            ),
            "orbit_direction": properties.get(
                "sat:orbit_state"
            ),
            "geometry": item.get("geometry"),
            "bbox": item.get("bbox"),
            "assets": item.get("assets", {})
        })

    return {
        "satellite": satellite_name,
        "collection": collection_id,
        "product_type": "Satellite Observation",
        "search_bbox": bbox,
        "date_range": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat()
        },
        "observations_found": len(observations),
        "observations": observations
    }