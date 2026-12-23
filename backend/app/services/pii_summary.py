def generate_pii_summary(detections: list) -> dict:
    """
    Generate a summary of detected PII by category.

    Args:
        detections: List of PII detections from detect_pii().

    Returns:
        Dictionary containing total detections and category-wise counts.
    """

    summary = {}

    for item in detections:
        category = item["entity_type"]

        summary[category] = summary.get(category, 0) + 1

    return {
        "total_detections": len(detections),
        "category_counts": summary
    }