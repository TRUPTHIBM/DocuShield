
from app.services.document_processor import extract_text
from app.services.pii_detector import detect_pii
from app.services.anonymizer import anonymize_text
from app.services.pii_summary import generate_pii_summary

# 1. Extract text from a sample document
file_path = "uploads/sample.txt"

original_text = extract_text(file_path)

# 2. Detect PII
detections = detect_pii(original_text)

# 3. Select categories to anonymize
selected_categories = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER"
]

# 4. Anonymize selected categories
anonymized_text = anonymize_text(
    original_text,
    detections,
    selected_categories
)

# 5. Generate category-wise summary
summary = generate_pii_summary(detections)

# 6. Display results
print("\n========== ORIGINAL DOCUMENT ==========")
print(original_text)

print("\n========== DETECTED PII ==========")
for item in detections:
    print(item)

print("\n========== PII SUMMARY ==========")
print(summary)

print("\n========== ANONYMIZED DOCUMENT ==========")
print(anonymized_text)
