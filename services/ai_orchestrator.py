from services.ai_service import analyze_satellite_image

from services.image_processing_service import validate_image

from services.result_fusion_service import fuse_analysis_results

from services.report_service import generate_environmental_report


def run_analysis(image_path: str, detection_results=None):

    # STEP 1: Validate image
    image_validation = validate_image(image_path)

    image_metadata = image_validation["metadata"]

    # STEP 2: Run Qwen
    qwen_result = analyze_satellite_image(image_path)

    # STEP 3: Prepare detection model placeholder
    if detection_results is None:
        detection_results = {
            "status": "pending",
            "message": "Detection models are not connected yet."
        }

    # STEP 4: Fuse results
    fused_results = fuse_analysis_results(
        image_metadata=image_metadata,
        qwen_result=qwen_result,
        detection_results=detection_results
    )

    # STEP 5: Generate environmental report
    report = generate_environmental_report(fused_results)

    # STEP 6: Return everything
    return {
        "status": "success",
        "report": report
    }