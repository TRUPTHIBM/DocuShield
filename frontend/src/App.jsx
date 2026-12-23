import { useState, useEffect } from "react";
import axios from "axios";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [file, setFile] = useState(null);
  const [detector, setDetector] = useState("presidio");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [selectedCategories, setSelectedCategories] = useState([]);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const handleAnalyze = async () => {
  if (!file) return;

  setLoading(true);
  setError("");
  setResult(null);

  const formData = new FormData();
  formData.append("file", file);

  try {
    const response = await axios.post(
      `${API_URL}/analyze?detector=${detector}`,
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      }
    );

    setResult(response.data);
setSelectedCategories(
  Object.keys(response.data.summary.category_counts)
);

await fetchHistory();

  } catch (err) {
    setError(
      err.response?.data?.detail || "Unable to analyze the document. Please try again."
    );
  } finally {
    setLoading(false);
  }
};


  const handleAnonymize = async () => {
    if (!result || selectedCategories.length === 0) {
      setError("Please select at least one category to anonymize.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const response = await axios.post(
        `${API_URL}/anonymize?document_id=${result.document_id}&detector=${detector}`,
        selectedCategories,
        { responseType: "blob" }
      );

      const blob = new Blob([response.data]);
      const url = window.URL.createObjectURL(blob);

      const link = document.createElement("a");
      link.href = url;
      link.download = `anonymized_${file.name}`;
      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);

      await fetchHistory();

    } catch (err) {
      setError("Unable to anonymize the document. Please try again.");
    } finally {
      setLoading(false);
    }
  };

    const handleHighlight = async () => {
    if (!result) return;

    setLoading(true);
    setError("");

    try {
      const response = await axios.post(
        `${API_URL}/highlight?document_id=${result.document_id}&detector=${detector}`,
        null,
        { responseType: "blob" }
      );

      const url = window.URL.createObjectURL(response.data);
      const link = document.createElement("a");

      link.href = url;
      link.download = `highlighted_${file.name}`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError("Unable to highlight the document. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async () => {
  try {
    setHistoryLoading(true);

    const response = await axios.get(`${API_URL}/documents`);

    setHistory(response.data.documents);
  } catch (err) {
    console.error("Failed to fetch document history:", err);
  } finally {
    setHistoryLoading(false);
  }
};

const renderHighlightedText = () => {
  if (!result?.extracted_text) return null;

  const text = result.extracted_text;
  const detections = [...result.detections].sort(
    (a, b) => a.start - b.start
  );

  const elements = [];
  let cursor = 0;

  detections.forEach((item, index) => {
    if (
      item.start < cursor ||
      item.start < 0 ||
      item.end > text.length ||
      item.start >= item.end
    ) {
      return;
    }

    if (cursor < item.start) {
      elements.push(
        <span key={`text-${index}`}>
          {text.slice(cursor, item.start)}
        </span>
      );
    }

    elements.push(
      <mark
        key={`pii-${index}`}
        className="pii-highlight"
      >
        {text.slice(item.start, item.end)}
      </mark>
    );

    cursor = item.end;
  });

  if (cursor < text.length) {
    elements.push(
      <span key="remaining">{text.slice(cursor)}</span>
    );
  }

  return elements;
};

useEffect(() => {
  fetchHistory();
}, []);

  return (
    <div className="app">
      <header className="header">
        <h1>DocuShield</h1>
        <p>AI-Powered Document Intelligence & PII Anonymization</p>
      </header>

      <main className="main-content">
        <section className="upload-section">
          <h2>Upload Your Document</h2>
          <p>Upload a PDF, DOCX, or TXT file to detect sensitive information.</p>

          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(e) => {
              const selectedFile = e.target.files[0] || null;

              setFile(selectedFile);
              setResult(null);
              setSelectedCategories([]);
              setError("");
            }}
          />

          <div className="detector-selection">
            <label htmlFor="detector">Detection Engine:</label>
            <select
              id="detector"
              value={detector}
              onChange={(e) => setDetector(e.target.value)}
            >
              <option value="presidio">Presidio + spaCy</option>
              <option value="llm">Qwen 2.5 3B (LLM)</option>
            </select>
          </div>

          <button onClick={handleAnalyze} disabled={!file || loading}>
            {loading ? "Analyzing..." : "Analyze Document"}
          </button>

          {error && <p className="error">{error}</p>}

          {result && (
  <section className="results-section">
    <h2>Analysis Results</h2>

    <div className="summary-card">
      <h3>PII Summary</h3>
      <p>Total detections: {result.summary.total_detections}</p>

      {Object.entries(result.summary.category_counts).map(
        ([category, count]) => (
          <p key={category}>
            {category}: {count}
          </p>
        )
      )}
    </div>

    <div className="categories-card">
  <h3>Select Categories to Anonymize</h3>

  {Object.keys(result.summary.category_counts).map((category) => (
    <label key={category} className="category-option">
      <input
        type="checkbox"
        checked={selectedCategories.includes(category)}
        onChange={(e) => {
          setSelectedCategories((previous) =>
            e.target.checked
              ? [...previous, category]
              : previous.filter((item) => item !== category)
          );
        }}
      />
      {category}
    </label>
  ))}
</div>


    <div className="preview-card">
      <h3>Document Preview – PII Highlighted</h3>

      <div className="document-preview">
        {renderHighlightedText()}
      </div>
    </div>


    <div className="detections-card">
      <h3>Detected Sensitive Information</h3>

      {result.detections.length === 0 ? (
        <p>No sensitive information detected.</p>
      ) : (
        result.detections.map((item, index) => (
          <div className="detection-item" key={index}>
            <strong>{item.entity_type}</strong>
            <span>{item.text}</span>
          </div>
        ))
      )}
    </div>

    <button
  onClick={handleAnonymize}
  disabled={loading || selectedCategories.length === 0}
>
  {loading ? "Processing..." : "Anonymize & Download"}
</button>

    <button
      onClick={handleHighlight}
      disabled={
        loading ||
        file?.name.toLowerCase().endsWith(".txt")
      }
    >
      {loading ? "Processing..." : "Highlight PII & Download"}
    </button>

{   file?.name.toLowerCase().endsWith(".txt") && (
      <p className="info-message">
        PII is highlighted in the document preview.
        Downloadable highlighting is available for PDF and DOCX files.
      </p>
    )}

  </section>
)}

        </section>

                <section className="history-section">
          <h2>Document History</h2>

          <button onClick={fetchHistory} disabled={historyLoading}>
            {historyLoading ? "Loading..." : "Refresh History"}
          </button>

          {history.length === 0 ? (
            <p>No previously analyzed documents.</p>
          ) : (
            <div className="history-list">
              {history.map((document) => (
                <div
                  className="history-item"
                  key={document.document_id}
                >
                  <h3>{document.filename}</h3>

                  <p>File type: {document.file_type.toUpperCase()}</p>

                  <p>
                    Detection model:{" "}
                    {document.detector === "presidio"
                      ? "Presidio + spaCy"
                      : document.detector === "llm"
                        ? "Qwen 2.5 3B"
                        : "Not recorded"}
                  </p>

                  <p>PII detections: {document.detection_count}</p>

                  <p>
                    Anonymization operations: {document.anonymization_count}
                  </p>

                  {document.anonymization_history?.length > 0 && (
                    <div className="anonymization-history">
                      <p><strong>Anonymization History:</strong></p>

                      {document.anonymization_history.map((record, index) => (
                        <div key={index}>
                          <p>
                            Operation {index + 1}:{" "}
                            {record.detector === "presidio"
                              ? "Presidio + spaCy"
                              : record.detector === "llm"
                                ? "Qwen 2.5 3B"
                                : "Not recorded"}
                          </p>

                          <p>
                            Categories: {record.selected_categories.join(", ")}
                          </p>

                          <p>
                            Processed:{" "}
                            {new Date(`${record.processed_at}Z`).toLocaleString("en-IN")}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}

                  <p>
                    Uploaded:{" "}
                    {new Date(`${document.upload_date}Z`).toLocaleString("en-IN", {
                    day: "2-digit",
                    month: "2-digit",
                    year: "numeric",
                    hour: "2-digit",
                    minute: "2-digit",
                    second: "2-digit",
                    hour12: true,
                  })}
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;