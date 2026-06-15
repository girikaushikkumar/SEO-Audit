import React, { useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { fetchAudit, startAudit } from "./api";
import { getIssueMeta, issueMeta } from "./issueMeta";
import "./styles.css";

function isValidUrl(value) {
  try {
    const url = new URL(value);
    return ["http:", "https:"].includes(url.protocol);
  } catch {
    return false;
  }
}

function AuditForm({ onRun, loading }) {
  const [url, setUrl] = useState("https://example.com");
  const [touched, setTouched] = useState(false);
  const valid = isValidUrl(url);

  async function handleSubmit(event) {
    event.preventDefault();
    setTouched(true);
    if (!valid) return;
    await onRun(url);
  }

  return (
    <form className="audit-form" onSubmit={handleSubmit}>
      <label htmlFor="url">Website URL</label>
      <div className="input-row">
        <input
          id="url"
          type="url"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          onBlur={() => setTouched(true)}
          placeholder="https://example.com"
          disabled={loading}
        />
        <button type="submit" disabled={loading || !valid}>
          {loading ? "Auditing..." : "Run audit"}
        </button>
      </div>
      {touched && !valid ? <p className="field-error">Enter a valid http or https URL.</p> : null}
    </form>
  );
}

function Summary({ audit }) {
  const totalIssues = audit.pages.reduce((count, page) => count + page.issues.length, 0);
  const non200 = audit.summary.non_200_pages || 0;
  const noindex = audit.summary.noindex_pages || 0;

  const cards = [
    ["Pages crawled", audit.summary.total_pages],
    ["Total issues", totalIssues],
    ["Non-200 pages", non200],
    ["Noindex pages", noindex],
  ];

  return (
    <section className="summary-grid" aria-label="Audit overview">
      {cards.map(([label, value]) => (
        <div className="metric" key={label}>
          <span>{label}</span>
          <strong>{value}</strong>
        </div>
      ))}
    </section>
  );
}

function IssueCounts({ audit }) {
  const counts = useMemo(() => {
    const issueCounts = {};
    for (const page of audit.pages) {
      for (const issue of page.issues) {
        issueCounts[issue] = (issueCounts[issue] || 0) + 1;
      }
    }
    return Object.entries(issueCounts).sort((a, b) => b[1] - a[1]);
  }, [audit]);

  if (counts.length === 0) {
    return <p className="empty-state">No issues detected across crawled pages.</p>;
  }

  return (
    <section className="panel">
      <div className="section-heading">
        <h2>Issues by Type</h2>
      </div>
      <div className="issue-counts">
        {counts.map(([issue, count]) => {
          const meta = getIssueMeta(issue);
          return (
            <div className="issue-count" key={issue}>
              <span className={`dot ${meta.severity}`} />
              <span>{meta.label}</span>
              <strong>{count}</strong>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function IssueBadge({ issue }) {
  const meta = getIssueMeta(issue);
  return <span className={`badge ${meta.severity}`}>{meta.label}</span>;
}

function PageRows({ pages }) {
  const [openRows, setOpenRows] = useState(() => new Set());

  function toggle(url) {
    setOpenRows((current) => {
      const next = new Set(current);
      if (next.has(url)) next.delete(url);
      else next.add(url);
      return next;
    });
  }

  return (
    <section className="panel">
      <div className="section-heading">
        <h2>Page Breakdown</h2>
      </div>
      <div className="page-list">
        {pages.map((page) => {
          const open = openRows.has(page.url);
          const worstSeverity = page.issues.some((issue) => issueMeta[issue]?.severity === "high")
            ? "high"
            : page.issues.length
              ? "medium"
              : "low";

          return (
            <article className="page-row" key={page.url}>
              <button className="page-summary" type="button" onClick={() => toggle(page.url)}>
                <span className={`status-line ${worstSeverity}`} />
                <span className="page-main">
                  <strong>{page.url}</strong>
                  <span>
                    HTTP {page.status_code || "failed"} · {page.issues.length} issue
                    {page.issues.length === 1 ? "" : "s"}
                  </span>
                </span>
                <span className="chevron">{open ? "−" : "+"}</span>
              </button>
              {open ? (
                <div className="page-detail">
                  <div className="badges">
                    {page.issues.length ? page.issues.map((issue) => <IssueBadge issue={issue} key={issue} />) : <span className="badge low">No issues</span>}
                  </div>
                  <dl className="metrics-list">
                    <div>
                      <dt>Title length</dt>
                      <dd>{page.metrics.title_length}</dd>
                    </div>
                    <div>
                      <dt>Meta description</dt>
                      <dd>{page.metrics.meta_description_length}</dd>
                    </div>
                    <div>
                      <dt>H1 count</dt>
                      <dd>{page.metrics.h1_count}</dd>
                    </div>
                    <div>
                      <dt>Page size</dt>
                      <dd>{page.metrics.page_size_kb} KB</dd>
                    </div>
                    <div>
                      <dt>Internal links</dt>
                      <dd>{page.metrics.internal_link_count}</dd>
                    </div>
                    <div>
                      <dt>Canonical</dt>
                      <dd>{page.metrics.canonical_present ? "Present" : "Missing"}</dd>
                    </div>
                  </dl>
                </div>
              ) : null}
            </article>
          );
        })}
      </div>
    </section>
  );
}

function Results({ audit }) {
  return (
    <main className="results">
      <div className="audit-title">
        <div>
          <p>Audit complete</p>
          <h1>{audit.url}</h1>
        </div>
        <span>{audit.audit_id}</span>
      </div>
      <Summary audit={audit} />
      <IssueCounts audit={audit} />
      <PageRows pages={audit.pages} />
      <section className="assumptions">
        <h2>Navigation Assumptions</h2>
        <ul>
          {audit.assumptions.map((assumption) => (
            <li key={assumption}>{assumption}</li>
          ))}
        </ul>
      </section>
    </main>
  );
}

function App() {
  const [audit, setAudit] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function runAudit(url) {
    setLoading(true);
    setError("");
    try {
      const started = await startAudit(url);
      const result = await fetchAudit(started.audit_id);
      setAudit(result);
    } catch (err) {
      setError(err.message || "Unable to run audit");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <span>Zensor SEO Audit</span>
          <strong>Technical SEO Interface</strong>
        </div>
      </header>

      <section className="start-section">
        <div className="start-copy">
          <p>Input URL → Run audit → Explore issues → Understand impact</p>
          <h1>Navigation-based technical SEO audits</h1>
        </div>
        <AuditForm onRun={runAudit} loading={loading} />
        {error ? <div className="error-banner">{error}</div> : null}
      </section>

      {loading && !audit ? <div className="loading-panel">Crawling primary navigation and checking page signals...</div> : null}
      {audit ? <Results audit={audit} /> : null}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
