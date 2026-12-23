
def find_all_occurrences(text, value):
    """Find every occurrence of a labelled value."""
    positions = []
    search_from = 0

    while True:
        position = text.find(value, search_from)

        if position == -1:
            break

        positions.append({
            "start": position,
            "end": position + len(value)
        })

        search_from = position + 1

    return positions


def make_annotations(text, entity_type, value):
    """Create manually specified ground-truth annotations."""
    return [
        {
            "entity_type": entity_type,
            "start": position["start"],
            "end": position["end"],
            "text": value
        }
        for position in find_all_occurrences(text, value)
    ]


evaluation_dataset = [
    {
        "name": "Basic personal information",
        "text": (
            "Employee: Rahul Sharma. "
            "Email: rahul@example.com. "
            "Phone: +91 98765 43210."
        ),
        "entities": [
            ("PERSON", "Rahul Sharma"),
            ("EMAIL_ADDRESS", "rahul@example.com"),
            ("PHONE_NUMBER", "+91 98765 43210")
        ]
    },

    {
        "name": "Natural language personal information",
        "text": (
            "This employment letter is issued to Ananya Rao. "
            "She can be contacted at ananya.rao@example.com "
            "or +91 98765 43210."
        ),
        "entities": [
            ("PERSON", "Ananya Rao"),
            ("EMAIL_ADDRESS", "ananya.rao@example.com"),
            ("PHONE_NUMBER", "+91 98765 43210")
        ]
    },

    {
        "name": "Multiple people and contact details",
        "text": (
            "The agreement is between Priya Nair and Arjun Mehta. "
            "Priya can be reached at priya.nair@example.com "
            "or +91 98765 43210. "
            "Arjun can be reached at arjun.mehta@example.com "
            "or +91 91234 56789."
        ),
        "entities": [
            ("PERSON", "Priya Nair"),
            ("PERSON", "Arjun Mehta"),
            ("EMAIL_ADDRESS", "priya.nair@example.com"),
            ("EMAIL_ADDRESS", "arjun.mehta@example.com"),
            ("PHONE_NUMBER", "+91 98765 43210"),
            ("PHONE_NUMBER", "+91 91234 56789")
        ]
    },
    {
        "name": "Indian identity documents",
        "text": (
            "Aadhaar: 2345 6789 1234. "
            "PAN: ABCDE1234F. "
            "Passport: A1234567."
        ),
        "entities": [
            ("IN_AADHAAR", "2345 6789 1234"),
            ("IN_PAN", "ABCDE1234F"),
            ("IN_PASSPORT", "A1234567")
        ]
    },
    {
        "name": "Banking information",
        "text": (
            "Bank Account Number: 123456789012. "
            "IFSC: HDFC0001234."
        ),
        "entities": [
            ("IN_BANK_ACCOUNT", "123456789012"),
            ("IN_IFSC", "HDFC0001234")
        ]
    },
    {
        "name": "Credit card information",
        "text": (
            "Customer: Rahul Sharma. "
            "Credit Card Number: 4532015112830366. "
            "Expiry Date: 12/28."
        ),
        "entities": [
            ("PERSON", "Rahul Sharma"),
            ("CREDIT_CARD", "4532015112830366"),
            ("DATE_TIME", "12/28")
        ]
    },
    {
        "name": "Repeated PII",
        "text": (
            "Employee: Rahul Sharma. "
            "Emergency Contact: Rahul Sharma. "
            "Email: rahul@example.com. "
            "Alternate Email: rahul@example.com."
        ),
        "entities": [
            ("PERSON", "Rahul Sharma"),
            ("EMAIL_ADDRESS", "rahul@example.com")
        ]
    },
    {
        "name": "Ordinary text without PII",
        "text": (
            "The development team will discuss "
            "the software architecture and project timeline."
        ),
        "entities": []
    },
    {
        "name": "Ordinary numbers and employee identifiers",
        "text": (
            "Employee ID: 123456789012. "
            "Project Code: 987654321. "
            "Department: Engineering. Version: 2026."
        ),
        "entities": []
    },

    {
        "name": "Dates and invalid numeric identifiers",
        "text": (
            "The project starts on 15/08/2026. "
            "The invoice number is 20261234. "
            "The product version is 3.8.0. "
            "The meeting is scheduled for 10:30 AM."
        ),
        "entities": [
            ("DATE_TIME", "15/08/2026"),
            ("DATE_TIME", "10:30 AM")
        ]
    },
    {
        "name": "Indian PIN code",
        "text": "Address: Bengaluru, Karnataka 560001.",
        "entities": [
            ("LOCATION", "Bengaluru"),
            ("LOCATION", "Karnataka"),
            ("IN_PIN_CODE", "560001")
        ]
    },
        {
        "name": "Invalid dates and times",
        "text": (
            "The event date is 32/15/2026. "
            "The meeting is at 15:75 PM. "
            "The valid date is 29/02/2024. "
            "The valid time is 09:45 AM."
        ),
        "entities": [
            ("DATE_TIME", "29/02/2024"),
            ("DATE_TIME", "09:45 AM")
        ]
    },
        {
        "name": "Unlabelled personal information",
        "text": (
            "The agreement was prepared by Sneha Kulkarni. "
            "For further communication, write to sneha.k@example.com "
            "or call 9876543210."
        ),
        "entities": [
            ("PERSON", "Sneha Kulkarni"),
            ("EMAIL_ADDRESS", "sneha.k@example.com"),
            ("PHONE_NUMBER", "9876543210")
        ]
    },
    {
        "name": "International contact information",
        "text": (
            "Contact Daniel Wilson at daniel.wilson@example.org. "
            "His international number is +1 415 555 2671."
        ),
        "entities": [
            ("PERSON", "Daniel Wilson"),
            ("EMAIL_ADDRESS", "daniel.wilson@example.org"),
            ("PHONE_NUMBER", "+1 415 555 2671")
        ]
    },
    {
        "name": "Financial and ordinary numeric information",
        "text": (
            "Card Number: 4532015112830366. "
            "Transaction ID: 202612345678. "
            "Amount: 45000.75. "
            "Branch Code: 123456."
        ),
        "entities": [
            ("CREDIT_CARD", "4532015112830366")
        ]
    }
]


# Convert manually specified labels into exact character positions.
for case in evaluation_dataset:
    annotations = []

    for entity_type, value in case["entities"]:
        annotations.extend(
            make_annotations(
                case["text"],
                entity_type,
                value
            )
        )

    case["annotations"] = annotations
