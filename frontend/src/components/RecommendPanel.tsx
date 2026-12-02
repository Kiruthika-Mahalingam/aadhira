import { useState, useRef, useEffect } from "react";
import { api, LawRecommendationResponse } from "../api";

interface RecommendPanelProps {
  initialSituation?: string;
  onNavigateToChat?: (situationText: string) => void;
}

function isSafeUrl(url: string): boolean {
  if (!url) return false;
  try {
    const parsed = new URL(url);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

export default function RecommendPanel({
  initialSituation = "",
  onNavigateToChat,
}: RecommendPanelProps) {
  const [situation, setSituation] = useState(initialSituation);
  const [result, setResult] = useState<LawRecommendationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const docsRef = useRef<HTMLDivElement | null>(null);
  const portalsRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (initialSituation && initialSituation !== situation) {
      setSituation(initialSituation);
    }
  }, [initialSituation]);

  async function handleSubmit() {
    if (!situation.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.recommendLaw(situation);
      setResult(res);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  function handleScrollToDocs() {
    docsRef.current?.scrollIntoView({ behavior: "smooth" });
  }

  function handleScrollToPortalsOrOpen() {
    if (result?.official_portals) {
      const firstValid = result.official_portals.find((p) => isSafeUrl(p.url));
      if (firstValid && isSafeUrl(firstValid.url)) {
        window.open(firstValid.url, "_blank", "noopener,noreferrer");
        return;
      }
    }
    portalsRef.current?.scrollIntoView({ behavior: "smooth" });
  }

  return (
    <div style={{ height: "100%", overflowY: "auto" }}>
      {/* STATEMENT OF FACTS INPUT CARD */}
      <div className="situation-card">
        <label className="situation-label">STATEMENT OF FACTS</label>
        <p className="situation-desc">
          Describe your legal situation in plain language. Aadhira will identify
          the possible legal issue, applicable laws, remedies, required
          documents, and recommended next steps.
        </p>
        <textarea
          value={situation}
          onChange={(e) => setSituation(e.target.value)}
          rows={3}
          placeholder="e.g. My landlord is refusing to return my security deposit after I vacated the flat."
        />
        <div className="situation-footer">
          <span className="char-count">
            {situation.trim().length > 0
              ? `${situation.trim().length} characters`
              : "No prior legal knowledge required."}
          </span>
          <button
            onClick={handleSubmit}
            disabled={loading || !situation.trim()}
            className="btn-primary"
          >
            {loading ? "Generating Action Plan..." : "Get Recommendations"}
          </button>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {/* STRUCTURED LEGAL ACTION PLAN RESULT */}
      {result && (
        <div className="result-wrap">
          {/* SECTION A: LEGAL ASSESSMENT */}
          <div className="findings-divider">
            <span className="findings-divider-line" />
            LEGAL ASSESSMENT
            <span className="findings-divider-line" />
          </div>

          <div className="section-grid">
            {/* Legal Issue Card */}
            <div className="section-card">
              <h4 className="section-header">
                <Marker letter="A" />
                Legal Issue
              </h4>
              {result.legal_issue ? (
                <div style={{ fontSize: "0.9rem", color: "var(--ink)" }}>
                  <div
                    style={{
                      display: "inline-block",
                      fontFamily: "var(--font-mono)",
                      fontSize: "0.68rem",
                      fontWeight: 600,
                      letterSpacing: "0.08em",
                      textTransform: "uppercase",
                      color: "var(--brass)",
                      background: "rgba(156, 122, 60, 0.1)",
                      border: "1px solid rgba(156, 122, 60, 0.25)",
                      padding: "2px 8px",
                      borderRadius: "4px",
                      marginBottom: "8px",
                    }}
                  >
                    {result.legal_issue.category || "Legal Issue"}
                  </div>
                  <div
                    style={{
                      fontWeight: 600,
                      marginBottom: "6px",
                      color: "var(--ink)",
                    }}
                  >
                    Possible issue: {result.legal_issue.identified_problem}
                  </div>
                  <p style={{ color: "var(--ink-light)", lineHeight: "1.5" }}>
                    {result.legal_issue.explanation}
                  </p>
                </div>
              ) : (
                <p className="section-empty">Based on the facts provided, a potential civil or legal dispute is indicated.</p>
              )}
            </div>

            {/* Applicable Laws Card */}
            <div className="section-card">
              <h4 className="section-header">
                <Marker letter="B" />
                Applicable Laws & Provisions
              </h4>
              {result.applicable_laws_structured &&
              result.applicable_laws_structured.length > 0 ? (
                <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                  {result.applicable_laws_structured.map((law, i) => (
                    <div
                      key={i}
                      style={{
                        paddingBottom: "8px",
                        borderBottom:
                          i < (result.applicable_laws_structured?.length || 0) - 1
                            ? "1px solid var(--line)"
                            : "none",
                      }}
                    >
                      <div style={{ fontWeight: 600, fontSize: "0.88rem", color: "var(--ink)" }}>
                        {law.law_name}
                        {law.section && (
                          <span
                            style={{
                              marginLeft: "6px",
                              fontFamily: "var(--font-mono)",
                              fontSize: "0.75rem",
                              color: "var(--brass)",
                              fontWeight: 500,
                            }}
                          >
                            (Section: {law.section})
                          </span>
                        )}
                      </div>
                      {law.why_relevant && (
                        <div style={{ fontSize: "0.82rem", color: "var(--ink-light)", marginTop: "2px" }}>
                          <strong>Why it may apply:</strong> {law.why_relevant}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : result.applicable_laws && result.applicable_laws.length > 0 ? (
                <ul className="section-list">
                  {result.applicable_laws.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p className="section-empty">No specific statutory provisions identified in context.</p>
              )}
            </div>
          </div>

          {/* SECTION B: REMEDY COMPARISON */}
          <div className="section-card">
            <h4 className="section-header">
              <Marker letter="C" />
              Available Remedies Comparison
            </h4>
            {result.remedies && result.remedies.length > 0 ? (
              <div style={{ overflowX: "auto", marginTop: "8px" }}>
                <table
                  style={{
                    width: "100%",
                    borderCollapse: "collapse",
                    fontSize: "0.86rem",
                    textAlign: "left",
                  }}
                >
                  <thead>
                    <tr
                      style={{
                        background: "rgba(31, 42, 56, 0.04)",
                        borderBottom: "2px solid var(--line)",
                        fontFamily: "var(--font-mono)",
                        fontSize: "0.72rem",
                        letterSpacing: "0.08em",
                        color: "var(--brass)",
                      }}
                    >
                      <th style={{ padding: "8px 12px" }}>ROUTE / FORUM</th>
                      <th style={{ padding: "8px 12px" }}>WHEN IT MAY BE SUITABLE</th>
                      <th style={{ padding: "8px 12px" }}>WHAT TO DO</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.remedies.map((r, idx) => (
                      <tr
                        key={idx}
                        style={{
                          borderBottom: "1px solid var(--line)",
                          background: idx % 2 === 0 ? "transparent" : "rgba(255, 255, 255, 0.5)",
                        }}
                      >
                        <td
                          style={{
                            padding: "10px 12px",
                            fontWeight: 600,
                            color: "var(--ink)",
                            verticalAlign: "top",
                          }}
                        >
                          {r.route}
                        </td>
                        <td
                          style={{
                            padding: "10px 12px",
                            color: "var(--ink-light)",
                            verticalAlign: "top",
                          }}
                        >
                          {r.suitability}
                        </td>
                        <td
                          style={{
                            padding: "10px 12px",
                            color: "var(--ink)",
                            verticalAlign: "top",
                          }}
                        >
                          {r.action}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
                <div>
                  <h5 style={{ fontSize: "0.84rem", color: "var(--ink)", fontWeight: 600 }}>Civil Remedies</h5>
                  <ul className="section-list">
                    {result.civil_remedies.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h5 style={{ fontSize: "0.84rem", color: "var(--ink)", fontWeight: 600 }}>Consumer Remedies</h5>
                  <ul className="section-list">
                    {result.consumer_remedies.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>

          {/* SECTION C: ELIGIBILITY & WHY THIS ROUTE */}
          {result.eligibility && (
            <div className="section-card">
              <h4 className="section-header">
                <Marker letter="D" />
                Why This Route May Apply & Conditions to Verify
              </h4>
              <div style={{ fontSize: "0.88rem", color: "var(--ink)", marginBottom: "10px" }}>
                <strong>Why this route may apply:</strong> {result.eligibility.why_it_applies}
              </div>
              {result.eligibility.conditions_to_verify &&
                result.eligibility.conditions_to_verify.length > 0 && (
                  <div>
                    <div
                      style={{
                        fontFamily: "var(--font-mono)",
                        fontSize: "0.72rem",
                        letterSpacing: "0.08em",
                        color: "var(--brass)",
                        marginBottom: "6px",
                        fontWeight: 600,
                      }}
                    >
                      CONDITIONS TO VERIFY:
                    </div>
                    <ul
                      style={{
                        listStyle: "none",
                        padding: 0,
                        margin: 0,
                        display: "flex",
                        flexDirection: "column",
                        gap: "6px",
                      }}
                    >
                      {result.eligibility.conditions_to_verify.map((cond, i) => (
                        <li
                          key={i}
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "8px",
                            fontSize: "0.85rem",
                            color: "var(--ink-light)",
                          }}
                        >
                          <svg
                            width="14"
                            height="14"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="var(--brass)"
                            strokeWidth="2.5"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            style={{ flexShrink: 0 }}
                          >
                            <polyline points="20 6 9 17 4 12" />
                          </svg>
                          <span>{cond}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
            </div>
          )}

          {/* SECTION D: STEP-BY-STEP ACTION PLAN */}
          <div className="section-card">
            <h4 className="section-header">
              <Marker letter="E" />
              Recommended Action Plan
            </h4>
            {result.action_plan && result.action_plan.length > 0 ? (
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
                  gap: "12px",
                  marginTop: "10px",
                }}
              >
                {result.action_plan.map((step, idx) => (
                  <div
                    key={idx}
                    style={{
                      background: "rgba(255, 255, 255, 0.9)",
                      border: "1px solid var(--line)",
                      borderRadius: "6px",
                      padding: "12px 14px",
                      display: "flex",
                      gap: "12px",
                      alignItems: "flex-start",
                    }}
                  >
                    <span
                      style={{
                        fontFamily: "var(--font-mono)",
                        fontSize: "0.85rem",
                        fontWeight: 700,
                        color: "var(--brass)",
                        background: "rgba(156, 122, 60, 0.1)",
                        padding: "2px 6px",
                        borderRadius: "4px",
                        flexShrink: 0,
                      }}
                    >
                      {String(idx + 1).padStart(2, "0")}
                    </span>
                    <span
                      style={{
                        fontSize: "0.86rem",
                        color: "var(--ink)",
                        lineHeight: "1.4",
                      }}
                    >
                      {step}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <ol className="section-list" style={{ listStyleType: "decimal" }}>
                {result.recommended_next_steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ol>
            )}
          </div>

          {/* SECTION E: REQUIRED DOCUMENTS */}
          <div className="section-card" ref={docsRef}>
            <h4 className="section-header">
              <Marker letter="F" />
              Required Documents & Evidence
            </h4>
            {result.required_documents && result.required_documents.length > 0 ? (
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))",
                  gap: "10px",
                  marginTop: "8px",
                }}
              >
                {result.required_documents.map((doc, idx) => {
                  const isRequired = doc.type && doc.type.toLowerCase().includes("required");
                  return (
                    <div
                      key={idx}
                      style={{
                        background: "rgba(255, 255, 255, 0.8)",
                        border: "1px solid var(--line)",
                        borderRadius: "6px",
                        padding: "10px 12px",
                        display: "flex",
                        flexDirection: "column",
                        gap: "4px",
                      }}
                    >
                      <div
                        style={{
                          fontSize: "0.68rem",
                          fontFamily: "var(--font-mono)",
                          fontWeight: 600,
                          color: isRequired ? "var(--seal)" : "var(--brass)",
                          textTransform: "uppercase",
                          letterSpacing: "0.05em",
                        }}
                      >
                        {isRequired ? "Required by authority/portal" : "Likely useful evidence"}
                      </div>
                      <div
                        style={{
                          fontSize: "0.86rem",
                          fontWeight: 600,
                          color: "var(--ink)",
                          display: "flex",
                          alignItems: "center",
                          gap: "6px",
                        }}
                      >
                        <svg
                          width="14"
                          height="14"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                        >
                          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                          <polyline points="14 2 14 8 20 8" />
                        </svg>
                        <span>{doc.name}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="section-empty">No specific document list specified. Maintain standard identity proof and written communications.</p>
            )}
          </div>

          {/* SECTION F: OFFICIAL AUTHORITIES & CLICKABLE PORTALS */}
          <div className="portals-card" ref={portalsRef}>
            <h4 className="section-header">
              <Marker letter="G" />
              Official Authorities & Clickable Portals
            </h4>
            {result.official_portals && result.official_portals.length > 0 ? (
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "12px",
                  marginTop: "10px",
                }}
              >
                {result.official_portals.map((p, i) => {
                  const safe = isSafeUrl(p.url);
                  return (
                    <div key={i} className="official-portal-card">
                      <div className="portal-badge">
                        {p.authority || "OFFICIAL PORTAL"}
                      </div>
                      <h4 className="portal-name">{p.name}</h4>
                      {p.description && <p className="portal-desc">{p.description}</p>}
                      {safe ? (
                        <a
                          href={p.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="portal-link-btn"
                        >
                          <span>Open Official Portal</span>
                          <svg
                            width="14"
                            height="14"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          >
                            <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                            <polyline points="15 3 21 3 21 9" />
                            <line x1="10" y1="14" x2="21" y2="3" />
                          </svg>
                        </a>
                      ) : (
                        <div
                          style={{
                            fontSize: "0.78rem",
                            fontFamily: "var(--font-mono)",
                            color: "var(--ink-light)",
                            fontStyle: "italic",
                          }}
                        >
                          Official portal link not available in the current knowledge base.
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            ) : result.relevant_portals && result.relevant_portals.length > 0 ? (
              <ul className="portals-list">
                {result.relevant_portals.map((p, i) => (
                  <li key={i}>
                    <b style={{ color: "var(--ink)" }}>{p.name}:</b> {p.url_or_description}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="section-empty">No specific official portal links available in the current knowledge base.</p>
            )}
          </div>

          {/* SECTION G: READY TO TAKE ACTION FOOTER */}
          <div className="action-plan-footer-bar">
            <div>
              <div
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.72rem",
                  letterSpacing: "0.12em",
                  color: "var(--brass-light)",
                  textTransform: "uppercase",
                }}
              >
                ACTION PLANNER READY
              </div>
              <h4 style={{ color: "var(--paper-white)", fontSize: "1.1rem", margin: "2px 0 0" }}>
                Ready to Take Action?
              </h4>
            </div>
            <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
              <button
                onClick={handleScrollToPortalsOrOpen}
                style={{
                  background: "var(--brass)",
                  color: "var(--paper-white)",
                  border: "none",
                  borderRadius: "6px",
                  padding: "8px 16px",
                  fontSize: "0.85rem",
                  fontWeight: 600,
                }}
              >
                Open Official Portal
              </button>
              <button
                onClick={handleScrollToDocs}
                style={{
                  background: "transparent",
                  color: "var(--paper-white)",
                  border: "1px solid var(--brass-light)",
                  borderRadius: "6px",
                  padding: "8px 16px",
                  fontSize: "0.85rem",
                  fontWeight: 500,
                }}
              >
                Review Required Documents
              </button>
              {onNavigateToChat && (
                <button
                  onClick={() => onNavigateToChat(situation)}
                  style={{
                    background: "rgba(255, 255, 255, 0.15)",
                    color: "var(--paper-white)",
                    border: "1px solid rgba(255, 255, 255, 0.3)",
                    borderRadius: "6px",
                    padding: "8px 16px",
                    fontSize: "0.85rem",
                    fontWeight: 500,
                  }}
                >
                  Ask Aadhira
                </button>
              )}
            </div>
          </div>

          {/* SOURCES FOOTER */}
          <div className="sources-line">
            Grounded in:{" "}
            {result.sources.length > 0
              ? result.sources.join(", ")
              : "general legal knowledge (verify with a licensed advocate)"}
          </div>
        </div>
      )}
    </div>
  );
}

function Marker({ letter }: { letter: string }) {
  return <span className="section-marker">{letter}</span>;
}