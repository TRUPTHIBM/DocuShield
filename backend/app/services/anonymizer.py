
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import (
    RecognizerResult,
    OperatorConfig
)


# Create the anonymization engine
anonymizer = AnonymizerEngine()


def anonymize_text(
    text: str,
    detections: list,
    selected_categories: list
) -> str:
    """
    Anonymize only the PII categories selected by the user.

    Args:
        text: Original extracted document text.
        detections: PII detections returned by detect_pii().
        selected_categories: Entity types selected for masking.

    Returns:
        Anonymized text.
    """

    if not text or not detections or not selected_categories:
        return text

    selected = set(selected_categories)

    # Convert our detections into Presidio's expected format
    analyzer_results = [
        RecognizerResult(
            entity_type=item["entity_type"],
            start=item["start"],
            end=item["end"],
            score=item.get("score", 0.5)
        )
        for item in detections
        if item["entity_type"] in selected
    ]

    # If no detected entities match the selected categories
    if not analyzer_results:
        return text

    # Replace each selected PII category with a label
    operators = {
        entity: OperatorConfig(
            "replace",
            {"new_value": f"[{entity}]"}
        )
        for entity in selected
    }

    result = anonymizer.anonymize(
        text=text,
        analyzer_results=analyzer_results,
        operators=operators
    )

    return result.text
