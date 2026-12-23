
import json
import urllib.request
import urllib.error
import re


OLLAMA_API_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def detect_pii_chunk(chunk: str) -> list:
    """
    Detect PII entities in a single text chunk using Qwen.
    """

   
    prompt = f"""
You are a strict PII extraction system.

Identify every occurrence of:
PERSON, EMAIL_ADDRESS, PHONE_NUMBER, LOCATION,
DATE_TIME, CREDIT_CARD, IN_AADHAAR, IN_PAN,
IN_PASSPORT, IN_BANK_ACCOUNT, IN_IFSC, IN_PIN_CODE.

IMPORTANT INDIAN PII IDENTIFICATION GUIDANCE:

1. IN_BANK_ACCOUNT:
   Identify Indian bank account numbers.
   These are typically numeric strings containing
   9 to 18 digits.
   Look carefully for labels such as:
   "Bank Account Number", "Account Number",
   "Account No", "A/C Number".
   Extract only the numeric account number,
   excluding the label.

2. IN_IFSC:
   Identify Indian IFSC codes.
   An IFSC code contains exactly 11 characters:
   - First four characters: uppercase letters.
   - Fifth character: 0.
   - Last six characters: uppercase letters or digits.
   Example format: HDFC0001234.
   Look for labels such as "IFSC" and "IFSC Code".
   Extract only the code.

3. DATE_TIME:
    Identify dates, including credit card expiry dates.

    Credit card expiry dates may use MM/YY or MM/YYYY.
    Look for labels such as:
    "Expiry Date", "Expiration Date", "Valid Thru".

    IMPORTANT:
    - Extract ONLY the date value.
    - Never include the field label.
    - For "Expiry Date: 12/28", return exactly "12/28".
    - Do not include punctuation.

4. IN_PIN_CODE:
   Identify Indian six-digit PIN codes.
   Extract the six digits separately from the address.

5. LOCATION:
   Identify city names, state names and other
   geographical locations separately.
   Do not combine a location with a PIN code.

STRICT RULES:
1. Analyse ONLY the input text below.
2. Extract every occurrence of every supported category.
3. Copy every value exactly as it appears.
4. Do not add or remove any characters.
5. Do not include surrounding punctuation.
6. Never invent or modify values.
7. Do not omit any entity.
8. Return only valid JSON.
9. If no PII exists, return an empty detections array.
10. Do not combine multiple PII entities into one detection.

Required JSON format:

{{
    "detections": [
        {{
            "entity_type": "PERSON",
            "text": "exact value"
        }}
    ]
}}

INPUT TEXT:
{chunk}
"""




    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0
        }
    }

    request = urllib.request.Request(
        OLLAMA_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=120
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Ollama: {error}"
        ) from error

    try:
        llm_output = json.loads(
            result["message"]["content"]
        )


    except (KeyError, TypeError, json.JSONDecodeError) as error:
        raise ValueError(
            "Ollama returned an invalid JSON response."
        ) from error

    detections = llm_output.get("detections", [])

    if not isinstance(detections, list):
        return []

    valid_detections = []

    allowed_categories = {
        "PERSON",
        "EMAIL_ADDRESS",
        "PHONE_NUMBER",
        "LOCATION",
        "DATE_TIME",
        "CREDIT_CARD",
        "IN_AADHAAR",
        "IN_PAN",
        "IN_PASSPORT",
        "IN_BANK_ACCOUNT",
        "IN_IFSC",
        "IN_PIN_CODE"
    }

    category_mapping = {
        "AADHAAR": "IN_AADHAAR",
        "PAN": "IN_PAN",
        "PASSPORT": "IN_PASSPORT",
        "BANK_ACCOUNT": "IN_BANK_ACCOUNT",
        "IFSC": "IN_IFSC",
        "PIN_CODE": "IN_PIN_CODE"
    }

    for item in detections:

        if not isinstance(item, dict):
            continue

        entity_type = item.get("entity_type")
        detected_text = item.get("text")

        entity_type = category_mapping.get(
            entity_type,
            entity_type
        )

        if entity_type not in allowed_categories:
            continue

        if not isinstance(detected_text, str):
            continue

        detected_text = detected_text.strip()

        if not detected_text:
            continue

        if detected_text not in chunk:
            continue

        valid_detections.append({
            "entity_type": entity_type,
            "text": detected_text
        })

    return valid_detections


def detect_pii_llm(text: str) -> list:
    """
    Detect PII across the complete document using
    overlapping chunks.

    Returns detections with positions relative to
    the original document.
    """

    if not text or not text.strip():
        return []

    all_detections = []

    start = 0

    while start < len(text):

        end = min(
            start + CHUNK_SIZE,
            len(text)
        )

        chunk = text[start:end]

        chunk_detections = detect_pii_chunk(chunk)

        for item in chunk_detections:

            entity_type = item.get("entity_type")
            detected_text = item.get("text")

            if not entity_type or not detected_text:
                continue

            search_from = 0

            while True:

                chunk_position = chunk.find(
                    detected_text,
                    search_from
                )

                if chunk_position == -1:
                    break

                original_start = start + chunk_position
                original_end = original_start + len(detected_text)

                detection = {
                    "entity_type": entity_type,
                    "start": original_start,
                    "end": original_end,
                    "text": detected_text
                }

                if detection not in all_detections:
                    all_detections.append(detection)

                search_from = chunk_position + 1

        if end == len(text):
            break

        start = end - CHUNK_OVERLAP


    # Detect Indian PIN codes using a deterministic pattern.
    pin_pattern = re.compile(r"(?<!\d)[1-9]\d{5}(?!\d)")

    for match in pin_pattern.finditer(text):
        start = match.start()
        end = match.end()
        pin_code = match.group()

        detection = {
            "entity_type": "IN_PIN_CODE",
            "start": start,
            "end": end,
            "text": pin_code
        }

        if detection not in all_detections:
            all_detections.append(detection)


    # Detect credit card expiry dates using labelled fields.
    expiry_pattern = re.compile(
        r"\b(?:expiry\s+date|expiration\s+date|valid\s+thru)"
        r"\s*:\s*(0[1-9]|1[0-2])\s*/\s*(\d{2}|\d{4})\b",
        re.IGNORECASE
    )

    for match in expiry_pattern.finditer(text):

        start = match.start(1)
        end = match.end(2)
        expiry_text = text[start:end]

        # Remove overlapping DATE_TIME detections
        # that include the field label or punctuation.
        all_detections = [
            item for item in all_detections
            if not (
                item["entity_type"] == "DATE_TIME"
                and item["start"] < end
                and item["end"] > start
            )
        ]

        all_detections.append({
            "entity_type": "DATE_TIME",
            "start": start,
            "end": end,
            "text": expiry_text
        })

    

   
    # Validate and correct common date and time detections.
    date_time_pattern = re.compile(
        r"\b(?:(\d{1,2})/(\d{1,2})/(\d{4})|"
        r"(\d{1,2}):(\d{2})\s*(AM|PM))\b",
        re.IGNORECASE
    )

    for match in date_time_pattern.finditer(text):

        start = match.start()
        end = match.end()
        detected_value = match.group(0)

        is_valid = True

        # Validate DD/MM/YYYY dates.
        if match.group(1):
            day = int(match.group(1))
            month = int(match.group(2))
            year = int(match.group(3))

            try:
                from datetime import date
                date(year, month, day)
            except ValueError:
                is_valid = False

        # Validate 12-hour clock times.
        else:
            hour = int(match.group(4))
            minute = int(match.group(5))

            if not (1 <= hour <= 12 and 0 <= minute <= 59):
                is_valid = False

        # Remove invalid DATE_TIME detections from the LLM output.
        if not is_valid:
            all_detections = [
                item for item in all_detections
                if not (
                    item["entity_type"] == "DATE_TIME"
                    and item["start"] < end
                    and item["end"] > start
                )
            ]
            continue

        # Check whether the exact detection already exists.
        already_detected = any(
            item["entity_type"] == "DATE_TIME"
            and item["start"] == start
            and item["end"] == end
            for item in all_detections
        )

        if not already_detected:
            all_detections.append({
                "entity_type": "DATE_TIME",
                "start": start,
                "end": end,
                "text": detected_value
            })

    
    # Fallback for names following explicitly labelled fields.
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
            for item in all_detections
        )

        if not already_detected:
            all_detections.append({
                "entity_type": "PERSON",
                "start": start,
                "end": end,
                "text": name
            })

        
    
    # Remove PIN-code digits from overlapping LOCATION detections.
    pin_detections = [
        item for item in all_detections
        if item["entity_type"] == "IN_PIN_CODE"
    ]

    for pin in pin_detections:
        cleaned_detections = []

        for item in all_detections:

            if (
                item["entity_type"] == "LOCATION"
                and item["start"] < pin["end"]
                and item["end"] > pin["start"]
            ):
                location_text = text[item["start"]:item["end"]]

                cleaned_text = location_text[
                    :pin["start"] - item["start"]
                ].rstrip(" ,")

                if cleaned_text:
                    cleaned_detections.append({
                        **item,
                        "end": item["start"] + len(cleaned_text),
                        "text": cleaned_text
                    })

            else:
                cleaned_detections.append(item)

        all_detections = cleaned_detections

    # Split comma-separated locations into individual entities.
    split_detections = []

    for item in all_detections:

        if item["entity_type"] == "LOCATION" and "," in item["text"]:

            parts = item["text"].split(",")
            current_position = item["start"]

            for part in parts:
                location_name = part.strip()

                if location_name:
                    start = text.find(location_name, current_position)
                    end = start + len(location_name)

                    split_detections.append({
                        **item,
                        "start": start,
                        "end": end,
                        "text": location_name
                    })

                    current_position = end

        else:
            split_detections.append(item)

    all_detections = split_detections

    # Remove DATE_TIME detections that overlap exactly with PIN codes.
    pin_spans = {
        (item["start"], item["end"])
        for item in all_detections
        if item["entity_type"] == "IN_PIN_CODE"
    }

    all_detections = [
        item for item in all_detections
        if not (
            item["entity_type"] == "DATE_TIME"
            and (item["start"], item["end"]) in pin_spans
        )
    ]


    all_detections.sort(
        key=lambda item: (item["start"], item["end"])
    )

    return all_detections
