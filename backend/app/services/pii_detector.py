import re
from presidio_analyzer import (
    AnalyzerEngine,
    Pattern,
    PatternRecognizer
)

from presidio_analyzer.predefined_recognizers import (
    CreditCardRecognizer
)
from presidio_analyzer.nlp_engine import NlpEngineProvider


# --------------------------------------------------
# 1. Configure the spaCy NLP engine
# --------------------------------------------------

NLP_CONFIGURATION = {
    "nlp_engine_name": "spacy",
    "models": [
        {
            "lang_code": "en",
            "model_name": "en_core_web_sm"
        }
    ]
}


provider = NlpEngineProvider(
    nlp_configuration=NLP_CONFIGURATION
)

nlp_engine = provider.create_engine()

analyzer = AnalyzerEngine(
    nlp_engine=nlp_engine,
    supported_languages=["en"]
)


# --------------------------------------------------
# 2. Indian mobile number recognizer
# --------------------------------------------------

indian_phone_recognizer = PatternRecognizer(
    supported_entity="PHONE_NUMBER",
    patterns=[
        Pattern(
            name="Indian mobile number",
            regex=r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)",
            score=0.95
        )
    ],
    supported_language="en"
)


# --------------------------------------------------
# 3. Aadhaar format recognizer
# --------------------------------------------------

aadhaar_recognizer = PatternRecognizer(
    supported_entity="IN_AADHAAR",
    patterns=[
        Pattern(
            name="Aadhaar-like number",
            regex=r"(?<!\d)[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?!\d)",
            score=0.90
        )
    ],
    supported_language="en",
    context=["aadhaar", "uid", "uidai"]
)

#---------------------------------------------------
#PAN Recognizer
#---------------------------------------------------
pan_recognizer = PatternRecognizer(
    supported_entity="IN_PAN",
    patterns=[
        Pattern(
            name="Indian PAN number",
            regex=r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
            score=0.95
        )
    ],
    supported_language="en",
    context=["pan", "pan number", "pan card"]
)

#--------------------------------------------------
#Passport Recognizer
#--------------------------------------------------
passport_recognizer = PatternRecognizer(
    supported_entity="IN_PASSPORT",
    patterns=[
        Pattern(
            name="Indian passport number",
            regex=r"\b[A-Z][0-9]{7}\b",
            score=0.95
        )
    ],
    supported_language="en",
    context=["passport", "passport number", "passport no"]
)


# --------------------------------------------------
# Indian IFSC code recognizer
# --------------------------------------------------

ifsc_recognizer = PatternRecognizer(
    supported_entity="IN_IFSC",
    patterns=[
        Pattern(
            name="Indian IFSC code",
            regex=r"\b[A-Z]{4}0[A-Z0-9]{6}\b",
            score=0.95
        )
    ],
    supported_language="en",
    context=["ifsc", "bank", "branch"]
)



# --------------------------------------------------
# Indian bank account number recognizer
# --------------------------------------------------

bank_account_recognizer = PatternRecognizer(
    supported_entity="IN_BANK_ACCOUNT",
    patterns=[
        Pattern(
            name="Indian bank account number",
            regex=r"\b\d{9,18}\b",
            score=0.75
        )
    ],
    supported_language="en",
    context=[
        "account number",
        "account no",
        "a/c number",
        "a/c no",
        "bank account",
        "account"
    ]
)


# --------------------------------------------------
# 4. Indian PIN code recognizer
# --------------------------------------------------

pin_code_recognizer = PatternRecognizer(
    supported_entity="IN_PIN_CODE",
    patterns=[
        Pattern(
            name="Indian PIN code",
            regex=r"(?<!\d)[1-9]\d{5}(?!\d)",
            score=0.90
        )
    ],
    supported_language="en",
    context=["pin", "pincode", "postal code", "address"]
)


# Register custom recognizers with Presidio
analyzer.registry.add_recognizer(indian_phone_recognizer)
analyzer.registry.add_recognizer(aadhaar_recognizer)
analyzer.registry.add_recognizer(pin_code_recognizer)
analyzer.registry.add_recognizer(CreditCardRecognizer())
analyzer.registry.add_recognizer(ifsc_recognizer)
analyzer.registry.add_recognizer(bank_account_recognizer)
analyzer.registry.add_recognizer(pan_recognizer)
analyzer.registry.add_recognizer(passport_recognizer)


# --------------------------------------------------
# 5. Detect PII in text
# --------------------------------------------------

def detect_pii(text: str) -> list:
    """
    Detect personally identifiable information
    using Presidio and custom Indian recognizers.
    """

    if not text or not text.strip():
        return []

    results = analyzer.analyze(
        text=text,
        language="en"
    )

    detections = []

    for result in results:

        detected_text = text[result.start:result.end]

        # Only accept passport numbers when explicitly labelled.
        if result.entity_type == "IN_PASSPORT":
            boundaries = [
                text.rfind(".", 0, result.start),
                text.rfind("\n", 0, result.start),
                text.rfind(";", 0, result.start)
            ]

            last_boundary = max(boundaries)
            preceding_text = text[last_boundary + 1:result.start]

            has_passport_label = re.search(
                r"\bpassport\s*"
                r"(?:number|no\.?|#)?\s*[:\-]?\s*$",
                preceding_text,
                re.IGNORECASE
            )

            if not has_passport_label:
                continue

        # A person name should not contain numeric characters.
        if (
            result.entity_type == "PERSON"
            and any(char.isdigit() for char in detected_text)
        ):
            continue

        # Only accept PAN numbers when explicitly labelled.
        if result.entity_type == "IN_PAN":
            boundaries = [
                text.rfind(".", 0, result.start),
                text.rfind("\n", 0, result.start),
                text.rfind(";", 0, result.start)
            ]

            last_boundary = max(boundaries)
            preceding_text = text[last_boundary + 1:result.start]

            has_pan_label = re.search(
                r"\bPAN(?:\s+card)?\s*"
                r"(?:number|no\.?|#)?\s*[:\-]?\s*$",
                preceding_text,
                re.IGNORECASE
            )

            if not has_pan_label:
                continue

        # Ignore PAN when spaCy identifies the label itself
        # as an organization.
        if (
            result.entity_type == "ORGANIZATION"
            and detected_text.upper() == "PAN"
        ):
            continue

        # Ignore US-specific entities because this application
        # currently focuses on Indian PII.
        if result.entity_type.startswith("US_"):
            continue

        # Organization names are not currently part of
        # the supported PII categories.
        if result.entity_type == "ORGANIZATION":
            continue

        # Ignore standalone years used as version numbers.
        if (
            result.entity_type == "DATE_TIME"
            and detected_text.isdigit()
            and len(detected_text) == 4
            and re.search(
                r"\b(?:version|ver|v)\s*[:#=\-]?\s*$",
                text[max(0, result.start - 20):result.start],
                re.IGNORECASE
            )
        ):
            continue



        # Reject invalid calendar dates classified as DATE_TIME.
        if result.entity_type == "DATE_TIME":
            date_match = re.fullmatch(
                r"(\d{1,2})/(\d{1,2})/(\d{4})",
                detected_text
            )

            if date_match:
                from datetime import date

                day, month, year = map(int, date_match.groups())

                try:
                    date(year, month, day)
                except ValueError:
                    continue

            # Reject invalid 12-hour clock times.
            time_match = re.fullmatch(
                r"(\d{1,2}):(\d{2})\s*(AM|PM)",
                detected_text,
                re.IGNORECASE
            )

            if time_match:
                hour = int(time_match.group(1))
                minute = int(time_match.group(2))

                if not (1 <= hour <= 12 and 0 <= minute <= 59):
                    continue

       
        # Ignore numeric identifiers incorrectly classified as DATE_TIME.
        if (
            result.entity_type == "DATE_TIME"
            and detected_text.isdigit()
            and len(detected_text) >= 8
        ):
            try:
                from datetime import datetime

                datetime.strptime(detected_text, "%Y%m%d")
            except ValueError:
                continue


        # Validate bank account numbers using
        # the immediately preceding sentence or line.
        if result.entity_type == "IN_BANK_ACCOUNT":

            boundaries = [
                text.rfind(".", 0, result.start),
                text.rfind("\n", 0, result.start),
                text.rfind(";", 0, result.start)
            ]

            last_boundary = max(boundaries)

            preceding_text = text[last_boundary + 1:result.start]

            has_account_label = re.search(
                r"(?:bank\s+)?account\s*(?:number|no\.?|#)"
                r"|a/c\s*(?:number|no\.?)",
                preceding_text,
                re.IGNORECASE
            )

            if not has_account_label:
                continue

        # Avoid document labels and field names
        # being identified as person names.
        if (
            result.entity_type == "PERSON"
            and detected_text.strip().lower()
            in {
                "email",
                "address",
                "phone",
                "mobile",
                "expiry date",
                "date of birth",
                "dob",
                "credit card",
                "account number",
                "employee id"
            }
        ):
            continue

        # Avoid URL detections inside email addresses.
        if result.entity_type == "URL":
            overlaps_email = any(
                other.entity_type == "EMAIL_ADDRESS"
                and result.start < other.end
                and result.end > other.start
                for other in results
            )

            if overlaps_email:
                continue

        detections.append({
            "entity_type": result.entity_type,
            "start": result.start,
            "end": result.end,
            "score": round(result.score, 2),
            "text": detected_text
        })


    # Fallback for names following explicitly labelled fields.
    # This handles repeated names that spaCy may miss.
    labelled_name_pattern = re.compile(
        r"\b(?:employee(?:\s+name)?|emergency\s+contact)"
        r"\s*:\s*"
        r"([A-Z][a-z]+(?:[ '-][A-Z][a-z]+){1,2})",
        re.IGNORECASE
    )

    for match in labelled_name_pattern.finditer(text):

        name = match.group(1)
        start = match.start(1)
        end = match.end(1)

        already_detected = any(
            item["entity_type"] == "PERSON"
            and item["start"] == start
            and item["end"] == end
            for item in detections
        )

        if not already_detected:
            detections.append({
                "entity_type": "PERSON",
                "start": start,
                "end": end,
                "score": 0.80,
                "text": name
            })


    # Prefer specific identifiers when detections overlap.
    priority = {
    "IN_AADHAAR": 8,
    "IN_PAN": 8,
    "IN_PASSPORT": 8,
    "IN_BANK_ACCOUNT": 8,
    "IN_IFSC": 8,
    "CREDIT_CARD": 8,
    "IN_PIN_CODE": 7,
    "PHONE_NUMBER": 6,
    "EMAIL_ADDRESS": 5,
    "DATE_TIME": 4,
    "LOCATION": 3,
    "PERSON": 2
}

    detections.sort(
        key=lambda item: (
            item["start"],
            item["end"],
            -priority.get(item["entity_type"], 0),
            -item["score"]
        )
    )

    filtered = []

    for item in detections:

        overlapping = [
            existing for existing in filtered
            if item["start"] < existing["end"]
            and item["end"] > existing["start"]
        ]

        if not overlapping:
            filtered.append(item)
            continue

        best_existing = max(
            overlapping,
            key=lambda existing: (
                priority.get(existing["entity_type"], 0),
                existing["score"]
            )
        )

        item_priority = priority.get(item["entity_type"], 0)
        existing_priority = priority.get(
            best_existing["entity_type"], 0
        )

        if item_priority > existing_priority:
            filtered = [
                existing for existing in filtered
                if existing not in overlapping
            ]
            filtered.append(item)

    return sorted(filtered, key=lambda item: item["start"])
