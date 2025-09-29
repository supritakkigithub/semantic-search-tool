import React, { useState, useEffect } from "react";
import Prism from "prismjs";
import "prismjs/themes/prism.css"; // you can switch to prism-okaidia.css for dark theme

export default function App() {
  const [url, setUrl] = useState("");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState([]);
  const [selected, setSelected] = useState(null);
  const [viewMode, setViewMode] = useState("text"); // "text" | "html"

  async function doSearch(e) {
    e && e.preventDefault();
    setError("");
    setResults([]);
    setLoading(true);
    try {
      if (!url || !query) throw new Error("Please enter both URL and query.");
      const r = await fetch("http://127.0.0.1:8000/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, query })
      });
      if (!r.ok) {
        const er = await r.json();
        throw new Error(er.detail || "Search failed");
      }
      const data = await r.json();
      setResults(data.results || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function getScoreClass(score) {
    if (score >= 0.8) return "badge-green";
    if (score >= 0.5) return "badge-yellow";
    return "badge-red";
  }

  function formatHTML(html) {
    try {
      const doc = new DOMParser().parseFromString(html, "text/html");
      return doc.body.innerHTML || html;
    } catch {
      return html;
    }
  }

  useEffect(() => {
    if (selected && viewMode === "html") {
      Prism.highlightAll();
    }
  }, [selected, viewMode]);

  return (
    <div className="app">
      <header className="header">
        <h1>Semantic Search Tool</h1>
        <p>Find the most relevant content chunks from any public web page.</p>
      </header>

      <form className="panel" onSubmit={doSearch}>
        <label>Website URL</label>
        <input
          value={url}
          onChange={e => setUrl(e.target.value)}
          placeholder="https://example.com/article"
        />
        <label>Search Query</label>
        <input
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="e.g., installation steps"
        />
        <div className="row">
          <button className="btn" type="submit" disabled={loading}>
            {loading ? "Searching..." : "Search"}
          </button>
          <span style={{ color: "#6b7280" }}>Returns top 10 chunks</span>
        </div>
      </form>

      {error && <div className="error">{error}</div>}

      <section className="results">
        <h2>Results</h2>
        {results.length === 0 && <p style={{ color: "#6b7280" }}>No results yet.</p>}
        {results.map(r => (
          <article key={r.chunk_id} className="card">
            <div className="card-main">
              <div>
                {r.text.slice(0, 320)}
                {r.text.length > 320 ? "…" : ""}
              </div>
              <div className="meta">
                <span className="badge">{r.word_count} words</span>
                <span className="badge">{r.token_count} tokens</span>
                {r.score != null && (
                  <span className={`badge ${getScoreClass(r.score)}`}>
                    {(r.score * 100).toFixed(1)}% match
                  </span>
                )}
              </div>
            </div>
            <div>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  setSelected(r);
                  setViewMode("text");
                }}
              >
                View
              </button>
              <br />
              <br />
              <a href={r.source_url} target="_blank" rel="noreferrer">
                Open Source
              </a>
            </div>
          </article>
        ))}
      </section>

      {selected && (
        <div className="modal" onClick={() => setSelected(null)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>Full Snippet</h3>

            <div className="meta" style={{ marginBottom: "12px" }}>
              <span className="badge">{selected.word_count} words</span>
              {selected.token_count != null && (
                <span className="badge">{selected.token_count} tokens</span>
              )}
              {selected.score != null && (
                <span className={`badge ${getScoreClass(selected.score)}`}>
                  {(selected.score * 100).toFixed(1)}% match
                </span>
              )}
            </div>

            <div className="row" style={{ marginBottom: "12px" }}>
              <button
                type="button"
                className="btn"
                style={{
                  background: viewMode === "text" ? "#4f46e5" : "#9ca3af"
                }}
                onClick={() => setViewMode("text")}
              >
                Clean Text
              </button>
              <button
                type="button"
                className="btn"
                style={{
                  background: viewMode === "html" ? "#4f46e5" : "#9ca3af"
                }}
                onClick={() => setViewMode("html")}
              >
                Raw HTML
              </button>
            </div>

            {viewMode === "text" ? (
              <pre
                style={{
                  whiteSpace: "pre-wrap",
                  wordBreak: "break-word",
                  lineHeight: "1.5",
                  fontSize: "0.95rem",
                  background: "#f9fafb",
                  padding: "12px",
                  borderRadius: "6px",
                  maxHeight: "400px",
                  overflow: "auto"
                }}
              >
                {selected.text}
              </pre>
            ) : (
              <pre
                style={{
                  background: "#f9fafb",
                  padding: "12px",
                  borderRadius: "6px",
                  maxHeight: "400px",
                  overflow: "auto",
                  fontSize: "0.9rem",
                  whiteSpace: "pre-wrap",
                  wordBreak: "break-word"
                }}
              >
                <code className="language-html">
                  {formatHTML(selected.html)}
                </code>
              </pre>
            )}

            <div className="row" style={{ marginTop: "12px" }}>
              <a
                className="btn"
                href={selected.source_url}
                target="_blank"
                rel="noreferrer"
              >
                Open Source
              </a>
              <button
                type="button"
                className="btn"
                onClick={() => setSelected(null)}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
