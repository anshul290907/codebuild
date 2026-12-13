from datetime import datetime, timezone
from pathlib import Path

from services.image_comparison_service import compare_satellite_images


# ===================================
# PROJECT CONFIGURATION
# ===================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOADS_DIR = PROJECT_ROOT / "uploads"


# ===================================
# REPORT COMPARISON
# ===================================

def compare_reports(previous_report: dict, latest_report: dict):

    """
    Compare two GeoPulse reports using:

    1. AI-generated interpretation comparison.
    2. Pixel-level image comparison.
    3. Visual change map generation.

    Note:
    Pixel differences are not scientifically verified
    environmental changes.
    """

    # -----------------------------------
    # EXTRACT REPORT INFORMATION
    # -----------------------------------

    previous_summary = (
        previous_report
        .get("executive_summary", {})
        .get("summary", "")
    )

    latest_summary = (
        latest_report
        .get("executive_summary", {})
        .get("summary", "")
    )

    previous_image = previous_report.get(
        "image_details", {}
    )

    latest_image = latest_report.get(
        "image_details", {}
    )

    # -----------------------------------
    # VALIDATION
    # -----------------------------------

    if not previous_summary or not latest_summary:
        raise ValueError(
            "Both reports must contain AI-generated summaries."
        )

    if previous_report.get("report_id") == latest_report.get("report_id"):
        raise ValueError(
            "Cannot compare a report with itself."
        )

    # -----------------------------------
    # GENERATE UNIQUE COMPARISON ID
    # -----------------------------------

    comparison_id = (
        "GPC-" +
        datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    )

    generated_at = datetime.now(
        timezone.utc
    ).isoformat()

    # -----------------------------------
    # PIXEL-LEVEL IMAGE COMPARISON
    # -----------------------------------

    previous_filename = previous_image.get("filename")
    latest_filename = latest_image.get("filename")

    pixel_comparison = {
        "status": "unavailable",
        "message": (
            "Image filenames are missing from one or both reports."
        )
    }

    if previous_filename and latest_filename:

        previous_path = (
            UPLOADS_DIR / Path(previous_filename).name
        )

        latest_path = (
            UPLOADS_DIR / Path(latest_filename).name
        )

        try:

            pixel_comparison = compare_satellite_images(
                str(previous_path),
                str(latest_path),
                comparison_id
            )

        except (FileNotFoundError, ValueError) as error:

            pixel_comparison = {
                "status": "unavailable",
                "message": str(error)
            }

    # -----------------------------------
    # FINAL COMPARISON RESPONSE
    # -----------------------------------

    return {

        "comparison_id": comparison_id,

        "generated_at": generated_at,

        "platform": "GeoPulse",

        "comparison_type": (
            "AI interpretation and pixel-level visual comparison"
        ),

        # Previous observation
        "previous_observation": {

            "report_id": previous_report.get("report_id"),

            "generated_at": previous_report.get("generated_at"),

            "image": previous_image,

            "interpretation": previous_summary

        },

        # Latest observation
        "latest_observation": {

            "report_id": latest_report.get("report_id"),

            "generated_at": latest_report.get("generated_at"),

            "image": latest_image,

            "interpretation": latest_summary

        },

        # Pixel comparison results
        "pixel_comparison": pixel_comparison,

        "comparison_status": "completed",

        # Environmental assessment
        "change_assessment": {

            "status": "requires_further_analysis",

            "message": (
                "AI interpretations and pixel-level visual differences "
                "are available. These results alone cannot establish "
                "actual environmental change."
            )

        },

        # Limitations
        "limitations": [

            "AI descriptions may differ even when the physical environment has not changed.",

            "Images may represent different geographical locations.",

            "Matching image dimensions do not establish geographical alignment.",

            "Lighting, atmospheric conditions and image quality can affect pixel differences.",

            "Geospatial alignment and radiometric normalization are required for reliable satellite comparisons.",

            "Validated environmental change detection is required to confirm actual changes."

        ],

        "verification_required": True

    }