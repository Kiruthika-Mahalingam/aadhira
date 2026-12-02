// import { useState } from "react";
// import { api, AnalysisResponse } from "../api";
// import RiskStamp from "./RiskStamp";

// export default function AnalyzePanel() {
//   const [file, setFile] = useState<File | null>(null);
//   const [result, setResult] = useState<AnalysisResponse | null>(null);
//   const [loading, setLoading] = useState(false);
//   const [downloading, setDownloading] = useState(false);
//   const [error, setError] = useState<string | null>(null);

//   async function handleUpload() {
//     if (!file) return;
//     setLoading(true);
//     setError(null);
//     try {
//       const res = await api.analyzeDocument(file);
//       setResult(res);
//     } catch (err) {
//       setError((err as Error).message);
//     } finally {
//       setLoading(false);
//     }
//   }

//   async function handleDownloadReport() {
//     if (!file) return;
//     setDownloading(true);
//     try {
//       const blob = await api.generateReport("default", file.name);
//       const url = URL.createObjectURL(blob);
//       const a = document.createElement("a");
//       a.href = url;
//       a.download = "legal_report.pdf";
//       a.click();
//       URL.revokeObjectURL(url);
//     } catch (err) {
//       setError((err as Error).message);
//     } finally {
//       setDownloading(false);
//     }
//   }

//   return (
//     <div className="h-full overflow-y-auto pr-1">
//       <div className="border-2 border-dashed border-ledger-brass/60 rounded-sm p-6 text-center bg-white/50">
//         <p className="text-sm text-ledger-inkLight mb-3">
//           Upload a contract (Rental Agreement, Employment Contract, NDA, Sale Deed, Loan
//           Agreement) as a text-based PDF.
//         </p>
//         <input
//           type="file"
//           accept="application/pdf"
//           onChange={(e) => setFile(e.target.files?.[0] ?? null)}
//           className="block mx-auto text-sm mb-3"
//         />
//         <button
//           onClick={handleUpload}
//           disabled={!file || loading}
//           className="bg-ledger-ink text-ledger-paper px-5 py-2 rounded-sm text-sm font-medium hover:bg-ledger-inkLight transition disabled:opacity-50"
//         >
//           {loading ? "Analyzing…" : "Analyze Document"}
//         </button>
//       </div>

//       {error && (
//         <div className="mt-4 bg-ledger-seal/10 border border-ledger-seal text-ledger-seal text-sm px-4 py-3 rounded-sm">
//           {error}
//         </div>
//       )}

//       {result && (
//         <div className="mt-6 space-y-6">
//           <div className="bg-white/70 border border-ledger-line rounded-sm p-5">
//             <div className="flex items-start justify-between gap-4 flex-wrap">
//               <div>
//                 <h3 className="font-display text-lg text-ledger-ink mb-1">
//                   Case File Summary — {result.document_type_guess.toUpperCase()}
//                 </h3>
//                 <p className="text-sm text-ledger-inkLight max-w-xl">{result.overall_summary}</p>
//               </div>
//               <div className="text-right">
//                 <div className="text-3xl font-display text-ledger-seal">{result.risk_score}/100</div>
//                 <RiskStamp level={result.risk_level} />
//               </div>
//             </div>
//             <button
//               onClick={handleDownloadReport}
//               disabled={downloading}
//               className="mt-4 text-sm border border-ledger-brass text-ledger-inkLight px-4 py-1.5 rounded-sm hover:bg-ledger-brass/10 transition disabled:opacity-50"
//             >
//               {downloading ? "Preparing PDF…" : "Download Full Report (PDF)"}
//             </button>
//           </div>

//           {result.missing_clauses.length > 0 && (
//             <div className="bg-ledger-brass/10 border border-ledger-brass rounded-sm p-4">
//               <h4 className="text-sm font-semibold text-ledger-ink mb-2">
//                 Missing / Expected Clauses
//               </h4>
//               <ul className="text-sm text-ledger-inkLight list-disc list-inside space-y-1">
//                 {result.missing_clauses.map((c) => (
//                   <li key={c} className="capitalize">{c}</li>
//                 ))}
//               </ul>
//             </div>
//           )}

//           <div className="space-y-3">
//             {result.clauses.map((c) => (
//               <div key={c.clause_number} className="bg-white/70 border border-ledger-line rounded-sm p-4">
//                 <div className="flex items-center justify-between gap-3 mb-2">
//                   <span className="font-mono text-xs text-ledger-brass">Clause {c.clause_number}</span>
//                   <RiskStamp level={c.risk_level} />
//                 </div>
//                 <p className="text-sm text-ledger-ink mb-2">{c.summary}</p>
//                 {c.risk_reason && (
//                   <p className="text-xs text-ledger-seal mb-1"><b>Risk:</b> {c.risk_reason}</p>
//                 )}
//                 {c.responsibilities && (
//                   <p className="text-xs text-ledger-inkLight mb-1"><b>Responsibilities:</b> {c.responsibilities}</p>
//                 )}
//                 {c.penalty && (
//                   <p className="text-xs text-ledger-inkLight"><b>Penalty:</b> {c.penalty}</p>
//                 )}
//               </div>
//             ))}
//           </div>
//         </div>
//       )}
//     </div>
//   );
// }


import { useState } from "react";
import { api, AnalysisResponse } from "../api";
import RiskStamp from "./RiskStamp";

export default function AnalyzePanel() {
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleUpload() {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.analyzeDocument(file);
      setResult(res);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleDownloadReport() {
    if (!file) return;
    setDownloading(true);
    try {
      const blob = await api.generateReport("default", file.name);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "legal_report.pdf";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setDownloading(false);
    }
  }

  return (
    <div style={{ height: "100%", overflowY: "auto" }}>
      <div className="upload-box">
        <p className="upload-text">
          Upload a contract (Rental Agreement, Employment Contract, NDA, Sale Deed, Loan
          Agreement) as a text-based PDF.
        </p>
        <input
          type="file"
          accept="application/pdf"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="upload-input"
        />
        <button onClick={handleUpload} disabled={!file || loading} className="btn-primary">
          {loading ? "Analyzing…" : "Analyze Document"}
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {result && (
        <div className="result-wrap">
          <div className="summary-card">
            <div>
              <h3 className="summary-title">
                Case File Summary — {result.document_type_guess.toUpperCase()}
              </h3>
              <p className="summary-text">{result.overall_summary}</p>
            </div>
            <div className="summary-score-wrap">
              <div className="summary-score">{result.risk_score}/100</div>
              <RiskStamp level={result.risk_level} />
            </div>
          </div>

          <button
            onClick={handleDownloadReport}
            disabled={downloading}
            className="btn-outline download-btn"
          >
            {downloading ? "Preparing PDF…" : "Download Full Report (PDF)"}
          </button>

          {result.missing_clauses.length > 0 && (
            <div className="missing-clauses-card">
              <h4 className="missing-clauses-title">Missing / Expected Clauses</h4>
              <ul className="missing-clauses-list">
                {result.missing_clauses.map((c) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="clauses-list">
            {result.clauses.map((c) => (
              <div key={c.clause_number} className="clause-card">
                <div className="clause-header">
                  <span className="clause-number">Clause {c.clause_number}</span>
                  <RiskStamp level={c.risk_level} />
                </div>
                <p className="clause-summary">{c.summary}</p>
                {c.risk_reason && (
                  <p className="clause-risk">
                    <b>Risk:</b> {c.risk_reason}
                  </p>
                )}
                {c.responsibilities && (
                  <p className="clause-responsibilities">
                    <b>Responsibilities:</b> {c.responsibilities}
                  </p>
                )}
                {c.penalty && (
                  <p className="clause-penalty">
                    <b>Penalty:</b> {c.penalty}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}