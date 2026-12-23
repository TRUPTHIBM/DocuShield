
import pymupdf as fitz
from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from copy import deepcopy


def highlight_pdf(
    file_path: str,
    detections: list,
    output_path: str
) -> str:
    """
    Highlight detected PII in the original PDF.
    """

    path = Path(file_path)

    if path.suffix.lower() != ".pdf":
        raise ValueError("This function supports PDF files only.")

    pdf = fitz.open(file_path)

    try:
        for page in pdf:
            for detection in detections:
                pii_text = detection["text"]

                matches = page.search_for(pii_text)

                for rect in matches:
                    annotation = page.add_highlight_annot(rect)
                    annotation.update()

        pdf.save(output_path)

    finally:
        pdf.close()

    return output_path



def highlight_docx(
    file_path: str,
    detections: list,
    output_path: str
) -> str:
    """
    Highlight detected PII in DOCX paragraphs and tables.
    """

    document = Document(file_path)

    def process_paragraph(paragraph):
        original_runs = list(paragraph.runs)

        if not original_runs:
            return

        full_text = "".join(run.text for run in original_runs)

        if not full_text:
            return

        # Find all detected PII positions in this paragraph.
        matches = []

        for item in detections:
            pii_text = item["text"]
            start = 0

            while True:
                position = full_text.find(pii_text, start)

                if position == -1:
                    break

                matches.append((
                    position,
                    position + len(pii_text)
                ))

                start = position + len(pii_text)

        if not matches:
            return

        # Preserve the original run formatting.
        new_segments = []
        current_position = 0

        for run in original_runs:
            run_text = run.text
            run_start = current_position
            run_end = run_start + len(run_text)

            boundaries = {run_start, run_end}

            for start, end in matches:
                if start < run_end and end > run_start:
                    boundaries.add(max(start, run_start))
                    boundaries.add(min(end, run_end))

            boundaries = sorted(boundaries)
            run_properties = deepcopy(run._r.rPr)

            for i in range(len(boundaries) - 1):
                start = boundaries[i]
                end = boundaries[i + 1]

                segment = full_text[start:end]

                if not segment:
                    continue

                is_pii = any(
                    match_start < end and match_end > start
                    for match_start, match_end in matches
                )

                new_segments.append((
                    segment,
                    run_properties,
                    is_pii
                ))

            current_position = run_end

        paragraph.clear()

        for segment, properties, is_pii in new_segments:
            new_run = paragraph.add_run(segment)

            if properties is not None:
                new_run._r.insert(0, deepcopy(properties))

            if is_pii:
                new_run.font.highlight_color = WD_COLOR_INDEX.YELLOW

    # Process ordinary paragraphs.
    for paragraph in document.paragraphs:
        process_paragraph(paragraph)

    # Process paragraphs inside tables.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    process_paragraph(paragraph)

    document.save(output_path)

    return output_path
