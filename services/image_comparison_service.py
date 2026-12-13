import cv2
import numpy as np

from pathlib import Path


# ===================================
# PROJECT CONFIGURATION
# ===================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CHANGE_MAP_DIR = PROJECT_ROOT / "uploads" / "change_maps"


# ===================================
# SATELLITE IMAGE COMPARISON
# ===================================

def compare_satellite_images(
    previous_image_path: str,
    latest_image_path: str,
    comparison_id: str
):

    """
    Compare two satellite images using pixel differences.

    Generates:
    1. Difference heatmap.
    2. Visual change overlay.
    3. Pixel difference statistics.
    """

    previous_path = Path(previous_image_path)
    latest_path = Path(latest_image_path)

    # -----------------------------------
    # VALIDATE IMAGE FILES
    # -----------------------------------

    if not previous_path.exists():
        raise FileNotFoundError("Previous image not found.")

    if not latest_path.exists():
        raise FileNotFoundError("Latest image not found.")

    previous_image = cv2.imread(str(previous_path))
    latest_image = cv2.imread(str(latest_path))

    if previous_image is None or latest_image is None:
        raise ValueError("Unable to read one or both images.")

    # -----------------------------------
    # MATCH IMAGE DIMENSIONS
    # -----------------------------------

    if previous_image.shape != latest_image.shape:

        latest_image = cv2.resize(
            latest_image,
            (
                previous_image.shape[1],
                previous_image.shape[0]
            )
        )

    # -----------------------------------
    # GRAYSCALE CONVERSION
    # -----------------------------------

    previous_gray = cv2.cvtColor(
        previous_image,
        cv2.COLOR_BGR2GRAY
    )

    latest_gray = cv2.cvtColor(
        latest_image,
        cv2.COLOR_BGR2GRAY
    )

    # -----------------------------------
    # PIXEL DIFFERENCE CALCULATION
    # -----------------------------------

    difference = cv2.absdiff(
        previous_gray,
        latest_gray
    )

    threshold_value = 30

    _, change_mask = cv2.threshold(
        difference,
        threshold_value,
        255,
        cv2.THRESH_BINARY
    )

    total_pixels = change_mask.size

    changed_pixels = np.count_nonzero(
        change_mask
    )

    unchanged_pixels = (
        total_pixels - changed_pixels
    )

    change_percentage = (
        changed_pixels / total_pixels
    ) * 100

    # -----------------------------------
    # CREATE OUTPUT DIRECTORY
    # -----------------------------------

    CHANGE_MAP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # -----------------------------------
    # GENERATE UNIQUE FILENAMES
    # -----------------------------------

    safe_id = "".join(
        character for character in comparison_id
        if character.isalnum() or character in "-_"
    )

    heatmap_filename = f"{safe_id}_heatmap.png"

    overlay_filename = f"{safe_id}_overlay.png"

    heatmap_path = CHANGE_MAP_DIR / heatmap_filename

    overlay_path = CHANGE_MAP_DIR / overlay_filename

    # -----------------------------------
    # GENERATE DIFFERENCE HEATMAP
    # -----------------------------------

    heatmap = cv2.applyColorMap(
        difference,
        cv2.COLORMAP_JET
    )

    # -----------------------------------
    # GENERATE CHANGE OVERLAY
    # -----------------------------------

    overlay = latest_image.copy()

    overlay[change_mask > 0] = [0, 0, 255]

    visual_map = cv2.addWeighted(
        latest_image,
        0.65,
        overlay,
        0.35,
        0
    )

    # -----------------------------------
    # SAVE VISUAL OUTPUTS
    # -----------------------------------

    heatmap_saved = cv2.imwrite(
        str(heatmap_path),
        heatmap
    )

    overlay_saved = cv2.imwrite(
        str(overlay_path),
        visual_map
    )

    if not heatmap_saved or not overlay_saved:
        raise RuntimeError(
            "Unable to save generated comparison images."
        )

    # -----------------------------------
    # RETURN COMPARISON RESULTS
    # -----------------------------------

    return {

        "status": "completed",

        "comparison_method": "Absolute pixel difference",

        "image_dimensions": {
            "width": previous_gray.shape[1],
            "height": previous_gray.shape[0]
        },

        "threshold": threshold_value,

        "total_pixels": int(total_pixels),

        "changed_pixels": int(changed_pixels),

        "unchanged_pixels": int(unchanged_pixels),

        "pixel_difference_percentage": round(
            float(change_percentage),
            2
        ),

        "visual_outputs": {

            "heatmap": f"/change-maps/{heatmap_filename}",

            "change_overlay": f"/change-maps/{overlay_filename}"

        },

        "interpretation": (
            "Highlighted pixels represent visual intensity differences. "
            "They are not independently verified environmental changes."
        )

    }