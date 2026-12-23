from app.services.pii_detector import detect_pii


test_cases = [
    {
        "name": "Person name",
        "text": "Employee Name: Rahul Sharma.",
        "expected": ["PERSON"]
    },
    {
        "name": "Email address",
        "text": "Email: rahul.sharma@example.com.",
        "expected": ["EMAIL_ADDRESS"]
    },
    {
        "name": "Indian phone number",
        "text": "Phone: +91 98765 43210.",
        "expected": ["PHONE_NUMBER"]
    },
    {
        "name": "Aadhaar number",
        "text": "Aadhaar Number: 2345 6789 0123.",
        "expected": ["IN_AADHAAR"]
    },
    {
        "name": "PAN number",
        "text": "PAN Number: ABCDE1234F.",
        "expected": ["IN_PAN"]
    },
    {
        "name": "Passport number",
        "text": "Passport Number: A1234567.",
        "expected": ["IN_PASSPORT"]
    },
    {
        "name": "Bank account number",
        "text": "Bank Account Number: 123456789012.",
        "expected": ["IN_BANK_ACCOUNT"]
    },
    {
        "name": "IFSC code",
        "text": "IFSC Code: HDFC0001234.",
        "expected": ["IN_IFSC"]
    },
    {
        "name": "Indian PIN code",
        "text": "PIN Code: 560001.",
        "expected": ["IN_PIN_CODE"]
    },
    {
        "name": "Credit card number",
        "text": "Card Number: 4111111111111111.",
        "expected": ["CREDIT_CARD"]
    },
    {
        "name": "Date of birth",
        "text": "Date of Birth: 15/08/2002.",
        "expected": ["DATE_TIME"]
    },
    {
        "name": "Employee ID false positive",
        "text": "Employee ID: 123456789012.",
        "expected": []
    },
    {
        "name": "Employee code false positive",
        "text": "Employee Code: ABCDE1234G.",
        "expected": []
    },
    {
        "name": "Unlabelled passport-like value",
        "text": "Employee details: A1234567.",
        "expected": []
    },
    {
    "name": "Multiple PII occurrences",
    "text": (
        "Employee: Rahul Sharma. "
        "Email: rahul@example.com. "
        "Alternate Email: rahul.work@example.com. "
        "Phone: +91 98765 43210. "
        "Alternate Phone: +91 98765 43211."
    ),
    "expected": [
        "PERSON",
        "EMAIL_ADDRESS",
        "PHONE_NUMBER"
    ]
}

]

print("TOTAL TEST CASES:", len(test_cases))


passed = 0

print("\n========== PII DETECTOR TEST RESULTS ==========\n")

for test in test_cases:

    detections = detect_pii(test["text"])

    actual = sorted(set(
        item["entity_type"] for item in detections
    ))

    expected = sorted(test["expected"])

    success = actual == expected

    if success:
        passed += 1

    print(f"Test: {test['name']}")
    print(f"Expected: {expected}")
    print(f"Actual:   {actual}")
    print(f"Result:   {'PASS' if success else 'FAIL'}")
    print("-" * 45)


print(f"\nPassed: {passed}/{len(test_cases)}")
print(f"Failed: {len(test_cases) - passed}/{len(test_cases)}")