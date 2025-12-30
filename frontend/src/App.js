import React, { useState } from "react";
import { api } from "./api";
import "./App.css";

export default function App() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);

    if (!file) {
      setError("Please choose a lab report image (png/jpg/jpeg).");
      return;
    }

    try {
      setLoading(true);
      const formData = new FormData();
      formData.append("file", file);

      const res = await api.post("/api/extract", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      if (res.data.success) setResult(res.data);
      else setError(res.data.error || "Failed to extract values.");
    } catch (err) {
      setError(err?.response?.data?.error || err.message);
    } finally {
      setLoading(false);
    }
  };

  const values = result?.extracted_values;

  return (
    <div className="App">
      <header className="App-header">
        <h1>Lab Report Reader</h1>
        <p>Extract sugar and cholesterol values from lab reports</p>
      </header>

      <form onSubmit={onSubmit} className="form-container">
        <input
          type="file"
          accept="image/png,image/jpeg"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Processing..." : "Upload & Extract"}
        </button>
      </form>

      {error && <div className="error">{error}</div>}

      {values && (
        <div className="result">
          <h2>Extracted Values:</h2>
          <div className="values-grid">
            <div className="value-card">
              <label>🩸 Sugar Level</label>
              <span>
                {values.sugar_level !== null
                  ? `${values.sugar_level} ${values.sugar_unit || "mg/dL"}`
                  : "Not detected"}
              </span>
            </div>

            <div className="value-card">
              <label>💉 Cholesterol Level</label>
              <span>
                {values.cholesterol_level !== null
                  ? `${values.cholesterol_level} ${values.cholesterol_unit || "mg/dL"}`
                  : "Not detected"}
              </span>
            </div>
          </div>

          <details style={{ marginTop: 20, padding: "0 20px" }}>
            <summary style={{ cursor: "pointer", fontWeight: "bold" }}>Show OCR Raw Text</summary>
            <pre style={{ whiteSpace: "pre-wrap", marginTop: 10, background: "#f7f7f7", padding: 12, borderRadius: 4, fontSize: "0.9rem" }}>
              {result.raw_text}
            </pre>
          </details>
        </div>
      )}
    </div>
  );
}
