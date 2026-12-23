# DocuShield – AI-Powered Document Intelligence and PII Anonymization

DocuShield is a web-based document intelligence application that uses AI and Natural Language Processing (NLP) to identify, classify, highlight, and anonymize Personally Identifiable Information (PII) in documents.

It supports PDF, DOCX, and TXT files and provides two detection approaches: Presidio with spaCy and a locally running Qwen 2.5 3B language model.

## 1. Key Features

- **Document Upload:** Upload PDF, DOCX, and TXT files.
- **Text Extraction:** Extract text from supported document formats.
- **Multiple PII Detectors:** Choose between Presidio + spaCy and Qwen 2.5 3B.
- **PII Detection and Classification:** Identify sensitive information and classify it into categories.
- **PII Summary:** View total detections and category-wise counts.
- **PII Highlighting:** Visually highlight detected PII in the application preview and generate downloadable highlighted PDF and DOCX documents.
- **Highlighted Downloads:** Download PDF and DOCX documents with PII highlighted.
- **Selective Anonymization:** Choose which PII categories to anonymize.
- **Anonymized Downloads:** Generate anonymized PDF, DOCX, and TXT files.
- **Document History:** View previously processed documents.
- **Anonymization History:** View selected categories, detector information, and processing timestamps.
- **Database Persistence:** Store document metadata, detected PII, and anonymization records using SQLite.

## 2. Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| NLP / PII Detection | Microsoft Presidio, spaCy |
| LLM | Qwen 2.5 3B |
| Local LLM Runtime | Ollama |
| Database | SQLite |
| ORM | SQLAlchemy |
| PDF Processing | PyMuPDF |
| DOCX Processing | python-docx |
| API Communication | Axios |

## 3. System Architecture

The application follows a frontend-backend architecture.

1. The user uploads a document through the React interface.
2. The frontend sends the document to the FastAPI backend.
3. The backend extracts the document text.
4. The selected detector identifies and classifies PII.
5. The backend returns detected entities and category-wise counts.
6. The frontend displays the extracted text with detected PII highlighted.
7. The user selects the categories to anonymize.
8. The backend generates an anonymized document.
9. Document metadata, detections, and anonymization records are stored in SQLite.

### PII Detection Approaches

**Presidio + spaCy**

Uses Microsoft Presidio's Analyzer Engine with spaCy and custom recognizers for Indian identity and financial information.

**Qwen 2.5 3B**

Uses a locally hosted Qwen 2.5 3B model through Ollama. The model identifies PII and returns structured JSON detections. The application validates detected categories and text spans before accepting results.

## 4. Supported PII Categories

The application supports the following categories:

| Category | Description |
|---|---|
| PERSON | Personal names |
| EMAIL_ADDRESS | Email addresses |
| PHONE_NUMBER | Phone numbers |
| LOCATION | Addresses and locations |
| DATE_TIME | Dates and time information |
| CREDIT_CARD | Credit card numbers |
| IN_AADHAAR | Indian Aadhaar numbers |
| IN_PAN | Indian PAN numbers |
| IN_PASSPORT | Indian passport numbers |
| IN_BANK_ACCOUNT | Bank account numbers |
| IN_IFSC | Indian IFSC codes |
| IN_PIN_CODE | Indian postal PIN codes |

Detection performance can vary depending on the document content and selected detector.

## 5. Project Structure

```text
pii-anonymization/
│
├── backend/
│   ├── app/
│   │   ├── database/
│   │   │   ├── __init__.py
│   │   │   ├── connection.py
│   │   │   └── models.py
│   │   │
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── anonymizer.py
│   │   │   ├── document_highlighter.py
│   │   │   ├── document_processor.py
│   │   │   ├── llm_detector.py
│   │   │   ├── pii_detector.py
│   │   │   └── pii_summary.py
│   │   │
│   │   ├── __init__.py
│   │   └── main.py
│   │
│   ├── evaluate_detectors.py
│   ├── evaluation_dataset.py
│   ├── requirements.txt
│   ├── test_pii_detector.py
│   └── test_pipeline.py
│
├── frontend/
│   ├── .gitignore
│   ├── eslint.config.js
│   ├── index.html
│   │
│   ├── public/
│   │   ├── favicon.svg
│   │   └── icons.svg
│   │
│   ├── src/
│   │   ├── assets/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   │
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

*Note: The structure above highlights the main project components. Other supporting files may also be present. Runtime files such as venv/, node_modules/, docushield.db, uploads/, and anonymized/ are intentionally excluded from version control.*

## 6. Installation and Setup

### Prerequisites

- Python 3.11
- Node.js and npm
- Ollama
- Qwen 2.5 3B model

### Step 1: Clone the repository

```bash
git clone https://github.com/TRUPTHIBM/DocuShield.git pii-anonymization
cd pii-anonymization
```

### Step 2: Set up the Python environment

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
```

### Step 3: Download the LLM

Install Ollama and download the model:

```bash
ollama pull qwen2.5:3b
```

Ensure Ollama is running before using the LLM detector.

### Step 4: Start the backend

```bash
cd backend
source ../venv/bin/activate
uvicorn app.main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Step 5: Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the frontend at:

```text
http://localhost:5173
```

## 7. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/analyze` | Upload and analyze a document |
| POST | `/anonymize` | Anonymize selected PII categories |
| POST | `/highlight` | Generate a highlighted PDF or DOCX |
| GET | `/documents` | Retrieve document and anonymization history |
| GET | `/health` | Check backend health |

Refer to the FastAPI Swagger documentation at `/docs` for request parameters and response details.

## 8. Database Design

DocuShield uses SQLite with SQLAlchemy ORM.

The database contains three main tables:

**Documents**
- Document ID
- Original filename
- File type
- Selected detector
- Upload timestamp

**Detections**
- Associated document ID
- Detected entity category
- Detected text
- Start and end positions
- Confidence score, when available

**Anonymization Records**
- Associated document ID
- Selected PII categories
- Detector used
- Processing timestamp

The database maintains relationships between documents, their detections, and their anonymization records.

## 9. Evaluation and Performance

Both detection approaches were evaluated using a manually labelled dataset containing 15 test documents and 40 expected PII annotations.

Evaluation uses exact entity category and text-span matching.

### Overall Results

| Metric | Presidio + spaCy | Qwen 2.5 3B |
|---|---:|---:|
| True Positives | 38 | 35 |
| False Positives | 2 | 1 |
| False Negatives | 0 | 3 |
| Precision | 95.00% | 97.22% |
| Recall | 100.00% | 92.11% |
| F1-score | 97.44% | 94.59% |

### Evaluation Observations

- Presidio + spaCy achieved a recall of 100% on the test dataset.
- Qwen 2.5 3B achieved a higher precision of 97.22%.
- Presidio produced two false positives involving ordinary numeric identifiers.
- Qwen missed two person-name detections and one credit-card detection, and produced one false positive.

These results are preliminary and apply only to the curated evaluation dataset. They should not be interpreted as guaranteed real-world detection accuracy.

### Run the Evaluation

From the backend directory:

```bash
python evaluate_detectors.py
```

### Run Detector Tests

```bash
python test_pii_detector.py
```

The detector test suite contains 15 test cases.

## 10. Limitations

- Scanned PDFs requiring OCR are not currently supported.
- Highlighted document downloads are supported for PDF and DOCX. TXT files display PII highlighting in the application preview.
- Generated anonymized documents may not preserve the original document's formatting and layout.
- Detection accuracy depends on the selected detector, document content, and context.
- The current implementation is a local prototype and does not include user authentication or role-based access control.
- Uploaded documents and detected PII are stored locally; production deployment would require stronger data protection and access controls.

## 11. Implementation Verification

The following steps can be used to verify the implementation locally.

### 1. Backend Setup
- Install the dependencies listed in `backend/requirements.txt`.
- Start the FastAPI backend using Uvicorn.
- The SQLite database (`docushield.db`) is created automatically when the backend initializes.

### 2. Frontend Setup
- Install frontend dependencies using `npm install`.
- Start the React development server using `npm run dev`.
- Access the application through the local development URL.

### 3. Functional Verification
Verify the following features through the application:

- Upload PDF, DOCX, and TXT documents.
- Extract document text and detect PII.
- Switch between Presidio and Qwen 2.5 3B detection.
- View detected PII and category-wise summaries.
- Select specific PII categories for anonymization.
- Download anonymized documents.
- Highlight detected PII in the original PDF and DOCX documents.
- View previously processed documents in the history section.

### 4. Database Verification
- SQLite stores document metadata and processing information.
- Detection records store identified PII categories and values.
- Anonymization records store the selected categories and anonymization history.
- Document history can be retrieved through the `/documents` API endpoint.

### 5. Automated Testing and Evaluation
The repository includes scripts for verifying detector functionality and evaluating detection performance:

- `test_pii_detector.py` – Tests PII detection functionality.
- `test_pipeline.py` – Tests the document processing and anonymization pipeline.
- `evaluate_detectors.py` – Evaluates detector performance using a manually annotated dataset.

### 6. Runtime Files
The following files and directories are generated locally during execution and are intentionally excluded from version control:

- `venv/` – Python virtual environment.
- `node_modules/` – Frontend dependencies.
- `docushield.db` – Local SQLite database.
- `uploads/` – Uploaded documents.
- `anonymized/` – Generated anonymized and highlighted documents.

These files are created or populated when the application runs and do not need to be committed to the repository.

## 12. Future Enhancements

- OCR support for scanned documents.
- Improved preservation of original document formatting.
- Enhanced detection of contextual and previously unseen PII.
- User authentication and role-based access control.
- PostgreSQL support for production deployment.
- Larger and more diverse evaluation datasets.
- Improved detection accuracy through further model evaluation and refinement.

## 13. Project Objective

DocuShield demonstrates how traditional NLP techniques and locally hosted Large Language Models can be combined to build a document intelligence application that helps identify and protect sensitive personal information.

The project compares rule-based and model-based detection approaches while providing an interactive workflow for reviewing, highlighting, and selectively anonymizing PII.

---

## 14. Project Information

- **Project:** DocuShield – AI-Powered Document Intelligence and PII Anonymization
- **Backend:** Python, FastAPI
- **Frontend:** React, Vite
- **Database:** SQLite
- **Detection Approaches:** Microsoft Presidio + spaCy and Qwen 2.5 3B
- **LLM Runtime:** Ollama
