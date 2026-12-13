from datetime import datetime, timezone


def generate_environmental_report(fused_results: dict):

    """
    Generate a structured GeoPulse environmental report
    from combined AI analysis results.
    """

    image_info = fused_results.get(
        "image_information", {}
    )

    analysis = fused_results.get("analysis", {})

    visual_analysis = analysis.get(
        "visual_interpretation", {}
    )

    detection_analysis = analysis.get(
        "detection_models", {}
    )

    reliability = fused_results.get(
        "reliability", {}
    )

    # Extract Qwen interpretation
    interpretation = visual_analysis.get(
        "result",
        "No visual interpretation available."
    )

    # Extract detection results
    detection_results = detection_analysis.get(
        "results", {}
    )

    # Build report
    report = {

        "report_id": (
            "GP-" +
            datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        ),

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "platform": "GeoPulse",

        "report_title": "Environmental Intelligence Report",

        "image_details": {
            "filename": image_info.get("filename"),
            "format": image_info.get("format"),
            "dimensions": {
                "width": image_info.get("width"),
                "height": image_info.get("height")
            }
        },

        "executive_summary": {
            "status": "AI-generated interpretation",
            "summary": interpretation
        },

        "detection_findings": {
            "status": detection_analysis.get(
                "status", "pending"
            ),
            "results": detection_results
        },

        "reliability_and_limitations": {
            "verified_by_detection_model": reliability.get(
                "verified_by_detection_model", False
            ),
            "human_verification_recommended": True,
            "limitations": reliability.get(
                "note",
                "Further verification is required."
            )
        },

        "recommended_next_steps": [
            "Compare imagery with historical satellite observations.",
            "Verify important findings using validated detection models.",
            "Use geographical metadata to establish the observation location.",
            "Seek ground-based confirmation before making operational decisions."
        ]

    }

    return report