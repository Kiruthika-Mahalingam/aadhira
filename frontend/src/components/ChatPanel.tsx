import { useState, useRef, useEffect } from "react";
import { api, OfficialResource } from "../api";
import RiskStamp from "./RiskStamp";

interface Message {
  role: "user" | "assistant";
  text: string;
  sources?: string[];
  confidence?: string;
  complaintPdfUrl?: string;
  complaintSubject?: string;
  complaintAuthority?: string;
  officialResources?: OfficialResource[];
}

interface ChatPanelProps {
  onNavigateToActionPlanner?: (situationText: string) => void;
}

function isSafeUrl(url: string): boolean {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

function renderBoldText(str: string) {
  const parts = str.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}

function renderInlineFormatting(str: string) {
  const parts: (string | JSX.Element)[] = [];
  const linkRegex = /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<]+)/g;

  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = linkRegex.exec(str)) !== null) {
    if (match.index > lastIndex) {
      parts.push(...renderBoldText(str.substring(lastIndex, match.index)));
    }

    const mdTitle = match[1];
    const mdUrl = match[2];
    const rawUrl = match[3];

    const targetUrl = mdUrl || rawUrl;
    const titleText = mdTitle || rawUrl.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "");

    if (isSafeUrl(targetUrl)) {
      parts.push(
        <a
          key={match.index}
          href={targetUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="chat-inline-link"
        >
          {titleText}
        </a>
      );
    } else {
      parts.push(titleText);
    }

    lastIndex = linkRegex.lastIndex;
  }

  if (lastIndex < str.length) {
    parts.push(...renderBoldText(str.substring(lastIndex)));
  }

  return parts;
}

function renderFormattedText(text: string) {
  const blocks = text.split(/\n\s*\n/);

  return blocks.map((block, bIdx) => {
    const lines = block.split("\n").map((l) => l.trim()).filter(Boolean);
    if (!lines.length) return null;

    const isBulletList = lines.every((l) => /^[*|-]\s+/.test(l));
    if (isBulletList) {
      return (
        <ul key={bIdx} className="chat-formatted-ul">
          {lines.map((line, lIdx) => (
            <li key={lIdx}>
              {renderInlineFormatting(line.replace(/^[*|-]\s+/, ""))}
            </li>
          ))}
        </ul>
      );
    }

    const isNumberedList = lines.every((l) => /^\d+\.\s+/.test(l));
    if (isNumberedList) {
      return (
        <ol key={bIdx} className="chat-formatted-ol">
          {lines.map((line, lIdx) => (
            <li key={lIdx}>
              {renderInlineFormatting(line.replace(/^\d+\.\s+/, ""))}
            </li>
          ))}
        </ol>
      );
    }

    return (
      <p key={bIdx} className="chat-formatted-p">
        {lines.map((line, lIdx) => (
          <span key={lIdx}>
            {renderInlineFormatting(line)}
            {lIdx < lines.length - 1 && <br />}
          </span>
        ))}
      </p>
    );
  });
}

const SAMPLE_QUESTIONS = [
  "Can my employer terminate me without notice?",
  "My landlord is not returning my deposit, what can I do?",
  "Is a non-compete clause enforceable in India?",
];

const LANGUAGES: { code: string; label: string; speechLang: string }[] = [
  { code: "en", label: "English", speechLang: "en-IN" },
  { code: "hi", label: "Hindi", speechLang: "hi-IN" },
  { code: "ta", label: "Tamil", speechLang: "ta-IN" },
  { code: "te", label: "Telugu", speechLang: "te-IN" },
  { code: "kn", label: "Kannada", speechLang: "kn-IN" },
  { code: "ml", label: "Malayalam", speechLang: "ml-IN" },
  { code: "bn", label: "Bengali", speechLang: "bn-IN" },
  { code: "mr", label: "Marathi", speechLang: "mr-IN" },
];

export default function ChatPanel({ onNavigateToActionPlanner }: ChatPanelProps = {}) {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text:
        "Hello! I'm Aadhira. Ask me any legal question and I'll search the knowledge base " +
        "before answering - every answer is grounded in a cited source document.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [language, setLanguage] = useState("en");
  const [recording, setRecording] = useState(false);
  const [speakingIndex, setSpeakingIndex] = useState<number | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<any>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send(question: string) {
    if (!question.trim() || loading) return;
    setMessages((prev) => [...prev, { role: "user", text: question }]);
    setInput("");
    setLoading(true);
    try {
      const res = await api.chat(question, "default", language);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.answer,
          sources: res.sources,
          confidence: res.confidence,
          complaintPdfUrl: res.complaint_pdf_url,
          complaintSubject: res.complaint_draft?.subject,
          complaintAuthority: res.complaint_draft?.authority_name,
          officialResources: res.official_resources,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: `Something went wrong reaching the backend: ${(err as Error).message}. ` +
            `Make sure the FastAPI server is running on port 8000.`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function toggleRecording() {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert(
        "Voice input isn't supported in this browser. Please use Chrome or Edge, or type your question instead."
      );
      return;
    }

    if (recording) {
      recognitionRef.current?.stop();
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = LANGUAGES.find((l) => l.code === language)?.speechLang ?? "en-IN";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onstart = () => setRecording(true);
    recognition.onend = () => setRecording(false);
    recognition.onerror = () => setRecording(false);
    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setInput(transcript);
    };

    recognitionRef.current = recognition;
    recognition.start();
  }

  async function speak(text: string, index: number) {
    if (speakingIndex === index) {
      audioRef.current?.pause();
      setSpeakingIndex(null);
      return;
    }
    try {
      setSpeakingIndex(index);
      const blob = await api.textToSpeech(text, language);
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => setSpeakingIndex(null);
      audio.onerror = () => setSpeakingIndex(null);
      await audio.play();
    } catch (err) {
      console.error("Text-to-speech failed:", err);
      setSpeakingIndex(null);
    }
  }

  return (
    <div className="chat-wrap">
      {/* Header bar: ASK COUNSEL & Language Selector */}
      <div className="chat-header-bar">
        <div className="chat-header-left">
          <h2 className="chat-docket-title">ASK COUNSEL</h2>
          <span className="chat-docket-sep">•</span>
          <span className="chat-subtitle-pill">Legal Assistant</span>
        </div>

        <div className="chat-lang-select-box" title="Answer language">
          <svg className="chat-lang-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="12" r="10" />
            <line x1="2" y1="12" x2="22" y2="12" />
            <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
          </svg>
          <select
            className="chat-lang-select"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
          >
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
          <svg className="chat-lang-chevron" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </div>
      </div>

      {/* Messages area */}
      <div className="chat-messages">
        {messages.map((m, i) => {
          if (i === 0 && m.role === "assistant") {
            return (
              <div key={i} className="chat-welcome-card">
                <div className="chat-welcome-header">
                  <div className="chat-welcome-seal">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M12 3v18" />
                      <path d="M5 8l7-5 7 5" />
                      <path d="M4 14l3-6 3 6a3 3 0 0 1-6 0z" />
                      <path d="M14 14l3-6 3 6a3 3 0 0 1-6 0z" />
                    </svg>
                  </div>
                  <div>
                    <h3 className="chat-welcome-title">Hello! I'm Aadhira.</h3>
                    <p className="chat-welcome-subtitle">Your Legal Assistant</p>
                  </div>
                </div>
                <div className="chat-welcome-body">
                  <p className="chat-welcome-text">
                    Ask me any legal question and I'll search the knowledge base before answering.
                  </p>
                  <div className="chat-welcome-footer">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                      <polyline points="9 12 11 14 15 10" />
                    </svg>
                    <span>Every answer is grounded in a cited source document.</span>
                  </div>
                </div>
              </div>
            );
          }

          return (
            <div key={i} className={`chat-row ${m.role}`}>
              <div className={`chat-bubble ${m.role}`}>
                {m.role === "assistant" && (
                  <div className="chat-assistant-meta">
                    <div className="chat-assistant-badge">
                      <svg className="chat-badge-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M12 3v18" />
                        <path d="M5 8l7-5 7 5" />
                        <path d="M4 14l3-6 3 6a3 3 0 0 1-6 0z" />
                        <path d="M14 14l3-6 3 6a3 3 0 0 1-6 0z" />
                      </svg>
                      <span>Aadhira</span>
                    </div>
                    <button
                      type="button"
                      className={`chat-speak-btn ${speakingIndex === i ? "speaking" : ""}`}
                      onClick={() => speak(m.text, i)}
                      title={speakingIndex === i ? "Pause reading" : "Read aloud"}
                    >
                      {speakingIndex === i ? (
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                          <rect x="6" y="4" width="4" height="16" />
                          <rect x="14" y="4" width="4" height="16" />
                        </svg>
                      ) : (
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                          <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07" />
                        </svg>
                      )}
                      <span>{speakingIndex === i ? "Pause" : "Listen"}</span>
                    </button>
                  </div>
                )}

                {m.role === "user" && (
                  <div className="chat-user-meta">
                    <span>You</span>
                  </div>
                )}

                <div className="chat-bubble-content">
                  {m.role === "user"
                    ? m.text.replace(/\*\*/g, "").replace(/^#+\s*/g, "").replace(/__/g, "").trim()
                    : renderFormattedText(m.text)}
                </div>

                {m.officialResources && m.officialResources.length > 0 && (
                  <div className="official-resources-block">
                    <div className="official-resources-title">
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <circle cx="12" cy="12" r="10" />
                        <line x1="12" y1="8" x2="12" y2="12" />
                        <line x1="12" y1="16" x2="12.01" y2="16" />
                      </svg>
                      <span>Official Resources</span>
                    </div>
                    <div className="official-resources-grid">
                      {m.officialResources.map((res, idx) => (
                        <div key={idx} className="official-portal-card">
                          <div className="portal-badge">OFFICIAL PORTAL</div>
                          <h4 className="portal-name">{res.name}</h4>
                          <p className="portal-desc">{res.description}</p>
                          <a
                            href={res.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="portal-link-btn"
                          >
                            <span>Open Official Portal</span>
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                              <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                              <polyline points="15 3 21 3 21 9" />
                              <line x1="10" y1="14" x2="21" y2="3" />
                            </svg>
                          </a>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {m.complaintPdfUrl && (
                  <div className="chat-file-card">
                    <div className="chat-file-icon">
                      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                        <polyline points="14 2 14 8 20 8" />
                      </svg>
                    </div>
                    <div className="chat-file-info">
                      <div className="chat-file-name">
                        {m.complaintSubject || "Formal Complaint"}
                      </div>
                      <div className="chat-file-meta">
                        PDF{m.complaintAuthority ? ` · ${m.complaintAuthority}` : ""}
                      </div>
                    </div>
                    <a
                      href={m.complaintPdfUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="chat-file-download-btn"
                    >
                      Download
                    </a>
                  </div>
                )}

                {m.sources && m.sources.length > 0 && (
                  <div className="chat-sources">
                    {m.confidence && (
                      <RiskStamp
                        level={
                          m.confidence === "High"
                            ? "Low"
                            : m.confidence === "Low"
                              ? "High"
                              : "Medium"
                        }
                      />
                    )}
                    <span className="chat-sources-text">
                      Sources: {m.sources.join(", ")}
                    </span>
                  </div>
                )}

                {m.role === "assistant" && onNavigateToActionPlanner && (
                  <div className="chat-action-plan-bridge">
                    <span
                      style={{
                        fontSize: "0.8rem",
                        color: "var(--ink-light)",
                        fontFamily: "var(--font-sans)",
                      }}
                    >
                      Want a structured action plan for this situation?
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        let userQuestion = "";
                        for (let j = i - 1; j >= 0; j--) {
                          if (messages[j].role === "user") {
                            userQuestion = messages[j].text;
                            break;
                          }
                        }
                        onNavigateToActionPlanner(userQuestion || m.text);
                      }}
                      style={{
                        background: "rgba(156, 122, 60, 0.1)",
                        color: "var(--brass)",
                        border: "1px solid rgba(156, 122, 60, 0.3)",
                        borderRadius: "6px",
                        padding: "4px 12px",
                        fontSize: "0.78rem",
                        fontWeight: 600,
                        cursor: "pointer",
                      }}
                    >
                      Create Legal Action Plan
                    </button>
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {loading && (
          <div className="chat-row assistant">
            <div className="chat-bubble assistant loading">
              <div className="chat-loading-indicator">
                <span className="chat-loading-spinner" />
                <span>Searching knowledge base and drafting response...</span>
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggested Questions Chips */}
      {messages.length <= 1 && (
        <div className="chat-suggestions-box">
          <div className="chat-suggestions-header">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="10" />
              <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />
              <line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>
            <span>Suggested Questions</span>
          </div>
          <div className="chat-suggestions-list">
            {SAMPLE_QUESTIONS.map((q) => (
              <button key={q} className="chat-suggestion-chip" onClick={() => send(q)}>
                <svg className="chip-prompt-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                </svg>
                <span className="chip-text">{q}</span>
                <svg className="chip-arrow" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="5" y1="12" x2="19" y2="12" />
                  <polyline points="12 5 19 12 12 19" />
                </svg>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input Composer */}
      <form
        className="chat-form"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <div className="chat-composer-wrapper">
          <button
            type="button"
            className={`chat-mic-btn ${recording ? "recording" : ""}`}
            onClick={toggleRecording}
            title={recording ? "Stop recording" : "Speak your question"}
          >
            {recording ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="6" width="12" height="12" rx="2" />
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="22" />
              </svg>
            )}
          </button>

          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={recording ? "Listening..." : "Ask a legal question..."}
            className="chat-input"
          />

          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="chat-send-btn"
          >
            <span>Ask</span>
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          </button>
        </div>
      </form>
    </div>
  );
}