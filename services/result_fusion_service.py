from datetime import datetime, timezone


def fuse_analysis_results(
    image_metadata: dict,
    qwen_result: dict,
    detection_results=None
):
    """
    Combines outputs from Qwen and external detection models
    into a unified GeoPulse analysis response.
    """

    if detection_results is None:
        detection_results = {
            "status": "pending",
            "message": "Detection models are not connected yet."
        }

    # Extract Qwen interpretation
    interpretation = qwen_result.get("analysis")

    if not interpretation:
        interpretation = "No AI interpretation available."

    # Extract detection model information
    detection_status = detection_results.get(
        "status", "unknown"
    )

    # Prepare unified response
    return {
        "platform": "GeoPulse",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "image_information": {
            "filename": image_metadata.get("filename"),
            "format": image_metadata.get("format"),
            "width": image_metadata.get("width"),
            "height": image_metadata.get("height"),
            "mode": image_metadata.get("mode"),
            "file_size_bytes": image_metadata.get(
                "file_size_bytes"
            )
        },

        "analysis": {

            "visual_interpretation": {
                "model": qwen_result.get("model"),
                "result": interpretation,
                "status": "completed"
            },

            "detection_models": {
                "status": detection_status,
                "results": detection_results
            }
        },

        "reliability": {
            "verified_by_detection_model": (
                detection_status == "completed"
            ),
            "human_verification_recommended": True,
            "note": (
                "AI interpretations are not independently "
                "verified environmental measurements. "
                "Confirm findings using validated detection "
                "models and appropriate reference data."
            )
        }
    }