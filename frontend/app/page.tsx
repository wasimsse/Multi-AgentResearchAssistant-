"use client";

import { useState, useCallback, useEffect } from "react";
import ReactMarkdown from "react-markdown";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";
const RUN_URL = API_BASE ? `${API_BASE}/run` : "/api/run";
const MODELS_URL = API_BASE ? `${API_BASE}/models` : "/api/models";
const INGEST_URL = API_BASE ? `${API_BASE}/ingest` : "/api/ingest";
const INGEST_SYNC_URL = API_BASE ? `${API_BASE}/ingest/sync` : "/api/ingest/sync";
const INGEST_STATUS_URL = API_BASE ? `${API_BASE}/ingest/status` : "/api/ingest/status";

type LLMModel = { id: string; label: string };

const FALLBACK_MODELS: LLMModel[] = [
  { id: "openai/gpt-4o-mini", label: "GPT-4o mini" },
  { id: "openai/gpt-4o", label: "GPT-4o" },
  { id: "anthropic/claude-3-haiku", label: "Claude 3 Haiku" },
  { id: "anthropic/claude-3-sonnet", label: "Claude 3 Sonnet" },
  { id: "google/gemini-2.0-flash-001", label: "Gemini 2.0 Flash" },
];

type TimelineStep = {
  agent: string;
  message: string;
  detail: string | null;
  tools?: string[];
  handoff?: string | null;
};

const AGENTS = ["Planner", "Search", "Analyzer", "Writer"];

export default function Home() {
  const [topic, setTopic] = useState("");
  const [localOnly, setLocalOnly] = useState(false);
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [notifyEmail, setNotifyEmail] = useState("");
  const [models, setModels] = useState<LLMModel[]>(FALLBACK_MODELS);
  const [running, setRunning] = useState(false);
  const [timeline, setTimeline] = useState<TimelineStep[]>([]);
  const [report, setReport] = useState<string | null>(null);
  const [toolsUsed, setToolsUsed] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [ingestStatus, setIngestStatus] = useState<number>(0);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [emailNotSentHint, setEmailNotSentHint] = useState<string | null>(null);

  useEffect(() => {
    fetch(MODELS_URL)
      .then((r) => r.ok && r.json())
      .then((data) => (data?.models?.length ? setModels(data.models) : null))
      .catch(() => {});
  }, []);

  const refreshIngestStatus = useCallback(() => {
    fetch(INGEST_STATUS_URL)
      .then((r) => r.ok && r.json())
      .then((data) => setIngestStatus(data?.count ?? 0))
      .catch(() => {});
  }, []);

  useEffect(() => { refreshIngestStatus(); }, [refreshIngestStatus]);

  const handleUpload = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadError(null);
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(INGEST_URL, { method: "POST", body: form });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err?.detail || "Upload failed");
      }
      refreshIngestStatus();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  }, [refreshIngestStatus]);

  const handleSync = useCallback(async () => {
    setUploadError(null);
    setUploading(true);
    try {
      const res = await fetch(INGEST_SYNC_URL, { method: "POST" });
      if (!res.ok) throw new Error("Sync failed");
      refreshIngestStatus();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Sync failed");
    } finally {
      setUploading(false);
    }
  }, [refreshIngestStatus]);

  const runWorkflow = useCallback(async () => {
    const t = (topic || "").trim();
    if (!t) {
      setError("Please enter a research topic.");
      return;
    }
    setError(null);
    setEmailNotSentHint(null);
    setRunning(true);
    setTimeline([]);
    setReport(null);
    setToolsUsed([]);

    try {
      const res = await fetch(RUN_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic: t,
          localOnly,
          model: selectedModel || undefined,
          notifyEmail: notifyEmail.trim() || undefined,
        }),
      });
      if (!res.ok) {
        const err = await res.text();
        if (res.status === 404)
          throw new Error("BACKEND_404: Start the backend first. cd backend && uvicorn app.main:app --reload --port 8001");
        throw new Error(err || `HTTP ${res.status}`);
      }
      const reader = res.body?.getReader();
      const decoder = new TextDecoder();
      if (!reader) throw new Error("No response body");

      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";
        for (const line of lines) {
          if (line.startsWith("data: ")) {
            try {
              const data = JSON.parse(line.slice(6));
              if (data.type === "timeline" && data.step) setTimeline((prev) => [...prev, data.step]);
              else if (data.type === "done") {
                setReport(data.report ?? null);
                setToolsUsed(Array.isArray(data.toolsUsed) ? data.toolsUsed : []);
                if (notifyEmail.trim() && data.emailSent === false) setEmailNotSentHint("Email not sent. Add SENDGRID_API_KEY or MAILGUN_* to backend/.env to enable.");
              } else if (data.type === "error") setError(data.message || "Unknown error");
            } catch (_) {}
          }
        }
      }
      if (buffer.startsWith("data: ")) {
        try {
          const data = JSON.parse(buffer.slice(6));
          if (data.type === "timeline" && data.step) setTimeline((prev) => [...prev, data.step]);
          else if (data.type === "done") {
            setReport(data.report ?? null);
            setToolsUsed(Array.isArray(data.toolsUsed) ? data.toolsUsed : []);
            if (notifyEmail.trim() && data.emailSent === false) setEmailNotSentHint("Email not sent. Add SENDGRID_API_KEY or MAILGUN_* to backend/.env to enable.");
          }
        } catch (_) {}
      }
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Request failed";
      setError(msg.startsWith("BACKEND_404:") ? msg.replace("BACKEND_404: ", "") : msg);
    } finally {
      setRunning(false);
    }
  }, [topic, localOnly, selectedModel, notifyEmail]);

  const completedAgents = new Set(timeline.filter((s) => s.message.includes("created") || s.message.includes("Found") || s.message.includes("complete") || s.message.includes("ready")).map((s) => s.agent));
  const currentAgent = running && timeline.length > 0 ? timeline[timeline.length - 1]?.agent : null;

  return (
    <main className="page">
      <header className="header">
        <div className="header-badge">Agentic AI</div>
        <h1>Moving Beyond Chatbots: Agentic AI in Practice</h1>
        <p className="subtitle">Multi-agent research assistant with automatic handoffs and tool orchestration</p>
      </header>

      <section className="input-section">
        <div className="input-card">
          <label className="label">Research topic</label>
          <textarea
            className="textarea"
            placeholder="e.g. Agentic AI, software architecture, climate change effects..."
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            rows={3}
            disabled={running}
          />
          <div className="controls">
            <label className="select-wrap">
              <span className="select-label">LLM</span>
              <select className="select" value={selectedModel} onChange={(e) => setSelectedModel(e.target.value)} disabled={running}>
                <option value="">Default</option>
                {models.map((m) => (
                  <option key={m.id} value={m.id}>{m.label}</option>
                ))}
              </select>
            </label>
            <label className="toggle">
              <input type="checkbox" checked={localOnly} onChange={(e) => setLocalOnly(e.target.checked)} disabled={running} />
              <span>Local docs only (RAG)</span>
            </label>
            <label className="input-email">
              <span className="select-label">Notify email (optional)</span>
              <input
                type="email"
                className="input"
                placeholder="you@example.com"
                value={notifyEmail}
                onChange={(e) => setNotifyEmail(e.target.value)}
                disabled={running}
              />
            </label>
            <button className="button" onClick={runWorkflow} disabled={running}>
              {running ? "Running…" : "Run Workflow"}
            </button>
          </div>
        </div>
        {error && <p className="error">{error}</p>}
        <div className="upload-card">
          <h3 className="upload-title">RAG documents</h3>
          <p className="upload-desc">Upload PDF, DOCX, or TXT to index for local-only search. {ingestStatus} chunk(s) indexed.</p>
          <div className="upload-actions">
            <label className="button button-secondary">
              <input type="file" accept=".pdf,.docx,.txt" onChange={handleUpload} disabled={uploading} style={{ display: "none" }} />
              {uploading ? "Uploading…" : "Upload file"}
            </label>
            <button type="button" className="button button-secondary" onClick={handleSync} disabled={uploading}>
              Sync folder
            </button>
          </div>
          {uploadError && <p className="error">{uploadError}</p>}
        </div>
      </section>

      <section className="flow-section">
        <h2 className="section-title">Agent workflow</h2>
        <div className="agent-flow">
          {AGENTS.map((agent, i) => (
            <div key={agent} className="flow-step">
              <div
                className={`agent-node ${completedAgents.has(agent) ? "done" : ""} ${currentAgent === agent ? "active" : ""}`}
                title={agent}
              >
                <span className="agent-icon">{agent === "Planner" ? "📋" : agent === "Search" ? "🔍" : agent === "Analyzer" ? "📊" : "✍️"}</span>
                <span className="agent-name">{agent}</span>
              </div>
              {i < AGENTS.length - 1 && (
                <div className="flow-arrow" aria-hidden>
                  <span>→</span>
                </div>
              )}
            </div>
          ))}
        </div>
        <p className="flow-hint">Agents automatically hand off tasks: Planner → Search → Analyzer → Writer</p>
      </section>

      <section className="output-section">
        <div className="block block-timeline">
          <h2 className="block-title">
            <span className="block-icon">📜</span>
            Agent activity & handoffs
          </h2>
          <div className="timeline">
            {timeline.length === 0 && !running && (
              <p className="muted">Timeline will show each agent’s work and how it assigns the next task.</p>
            )}
            {timeline.map((step, i) => (
              <div key={i} className="timeline-card">
                <div className="timeline-header">
                  <span className="step-agent">{step.agent}</span>
                  <span className="step-message">{step.message}</span>
                  {step.tools && step.tools.length > 0 && (
                    <span className="step-tools">Tools: {step.tools.join(", ")}</span>
                  )}
                </div>
                {step.handoff && (
                  <div className="step-handoff">↳ {step.handoff}</div>
                )}
                {step.detail && <pre className="step-detail">{step.detail}</pre>}
              </div>
            ))}
          </div>
        </div>

        {toolsUsed.length > 0 && (
          <div className="block block-tools">
            <h2 className="block-title">
              <span className="block-icon">🛠️</span>
              Tools used in this run
            </h2>
            <div className="tools-grid">
              {toolsUsed.map((t) => (
                <span key={t} className="tool-badge">{t}</span>
              ))}
            </div>
          </div>
        )}

        <div className="block block-report">
          <h2 className="block-title">
            <span className="block-icon">📄</span>
            Final report
          </h2>
          <div className="report">
            {report === null && !running && (
              <p className="muted">Report will appear when the Writer agent completes.</p>
            )}
            {report && (
              <>
                <div className="markdown">
                  <ReactMarkdown>{report}</ReactMarkdown>
                </div>
                {emailNotSentHint && <p className="error" style={{ marginTop: "1rem" }}>{emailNotSentHint}</p>}
              </>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
