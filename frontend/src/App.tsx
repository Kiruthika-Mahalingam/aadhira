// // // // import { useState } from "react";
// // // // import ChatPanel from "./components/ChatPanel";
// // // // import AnalyzePanel from "./components/AnalyzePanel";
// // // // import RecommendPanel from "./components/RecommendPanel";

// // // // type Tab = "chat" | "analyze" | "recommend";

// // // // const TABS: { id: Tab; label: string; sub: string }[] = [
// // // //   { id: "chat", label: "Ask", sub: "Phase 1 — RAG Chat" },
// // // //   { id: "analyze", label: "Analyze", sub: "Phase 2/3/5 — Contracts" },
// // // //   { id: "recommend", label: "Recommend", sub: "Phase 4 — Laws" },
// // // // ];

// // // // export default function App() {
// // // //   const [tab, setTab] = useState<Tab>("chat");

// // // //   return (
// // // //     <div className="h-screen flex flex-col overflow-hidden">
// // // //       <header className="border-b-2 border-ledger-ink px-6 md:px-10 py-5 flex items-baseline justify-between">
// // // //         <div>
// // // //           <h1 className="font-display text-2xl md:text-3xl text-ledger-ink tracking-tight">
// // // //             Digital Lawyer
// // // //           </h1>
// // // //           <p className="text-xs font-mono text-ledger-brass mt-0.5 tracking-wide">
// // // //             AI LEGAL ASSISTANT · RAG-GROUNDED · CASE FILE No. 0001
// // // //           </p>
// // // //         </div>
// // // //         <p className="text-xs text-ledger-inkLight max-w-[220px] text-right hidden md:block">
// // // //           General legal information, not a substitute for a licensed advocate.
// // // //         </p>
// // // //       </header>

// // // //       <div className="flex gap-1 px-6 md:px-10 pt-4">
// // // //         {TABS.map((t) => (
// // // //           <button
// // // //             key={t.id}
// // // //             onClick={() => setTab(t.id)}
// // // //             data-active={tab === t.id}
// // // //             className={`case-tab px-5 pt-2.5 pb-2 text-sm font-medium transition ${
// // // //               tab === t.id
// // // //                 ? "text-ledger-ink border-t border-x border-ledger-line"
// // // //                 : "text-ledger-inkLight/70"
// // // //             }`}
// // // //           >
// // // //             <span className="block">{t.label}</span>
// // // //             <span className="block text-[0.65rem] font-mono opacity-70">{t.sub}</span>
// // // //           </button>
// // // //         ))}
// // // //       </div>

// // // //       <main className="flex-1 min-h-0 bg-white/40 border-t border-ledger-line px-6 md:px-10 py-6 flex">
// // // //         <div className="max-w-4xl mx-auto w-full h-[calc(100vh-13rem)]">
// // // //           {tab === "chat" && <ChatPanel />}
// // // //           {tab === "analyze" && <AnalyzePanel />}
// // // //           {tab === "recommend" && <RecommendPanel />}
// // // //         </div>
// // // //       </main>

// // // //       <footer className="text-center text-[0.7rem] font-mono text-ledger-inkLight py-3 border-t border-ledger-line">
       
// // // //       </footer>
// // // //     </div>
// // // //   );
// // // // }


// // // import { useState } from "react";
// // // import ChatPanel from "./components/ChatPanel";
// // // import AnalyzePanel from "./components/AnalyzePanel";
// // // import RecommendPanel from "./components/RecommendPanel";

// // // type Tab = "chat" | "analyze" | "recommend";

// // // const TABS: {
// // //   id: Tab;
// // //   letter: string;
// // //   title: string;
// // //   subtitle: string;
// // //   docket: string;
// // // }[] = [
// // //   {
// // //     id: "chat",
// // //     letter: "A",
// // //     title: "Ask Counsel",
// // //     subtitle: "RAG-grounded chat",
// // //     docket: "Docket — Ask Counsel",
// // //   },
// // //   {
// // //     id: "analyze",
// // //     letter: "B",
// // //     title: "Analyze",
// // //     subtitle: "Contract review",
// // //     docket: "Docket — Contract Analysis",
// // //   },
// // //   {
// // //     id: "recommend",
// // //     letter: "C",
// // //     title: "Recommend",
// // //     subtitle: "Statute lookup",
// // //     docket: "Docket — Statute Recommendations",
// // //   },
// // // ];

// // // export default function App() {
// // //   const [tab, setTab] = useState<Tab>("chat");
// // //   const active = TABS.find((t) => t.id === tab)!;

// // //   return (
// // //     <div className="app-shell">
// // //       {/* Header — case file cover sheet */}
// // //       <header className="header-plate">
// // //         <div className="brand-row">
// // //           <div className="brand-seal">⚖</div>
// // //           <div>
// // //             <div className="brand-title">Digital Lawyer</div>
// // //             <div className="brand-meta">
// // //               File No. 2026-0001 · RAG-Grounded Research Assistant
// // //             </div>
// // //           </div>
// // //         </div>

// // //         <div className="header-right">
// // //           <div className="status-stamp">
// // //             <span className="dot" />
// // //             Live
// // //           </div>
// // //           <div className="stack-line"></div>
// // //         </div>
// // //       </header>

// // //       {/* Exhibit tabs */}
// // //       <nav className="tab-row">
// // //         {TABS.map((t) => (
// // //           <button
// // //             key={t.id}
// // //             className="case-tab"
// // //             data-active={tab === t.id}
// // //             onClick={() => setTab(t.id)}
// // //           >
// // //             <span className="tab-letter">{t.letter}</span>
// // //             <span className="tab-copy">
// // //               <span className="tab-title">{t.title}</span>
// // //               <span className="tab-subtitle">{t.subtitle}</span>
// // //             </span>
// // //           </button>
// // //         ))}
// // //       </nav>

// // //       {/* Document panel */}
// // //       <main>
// // //         <div className="glass">
// // //           <div className="doc-panel-head">{active.docket}</div>
// // //           <div className="doc-panel-body">
// // //             {tab === "chat" && <ChatPanel />}
// // //             {tab === "analyze" && <AnalyzePanel />}
// // //             {tab === "recommend" && <RecommendPanel />}
// // //           </div>
// // //         </div>
// // //       </main>

// // //       <footer className="footer-strip">
// // //         General legal information a substitute for a licensed
// // //         advocate · © 2026 Digital Lawyer
// // //       </footer>
// // //     </div>
// // //   );
// // // }



// // import { useState } from "react";
// // import ChatPanel from "./components/ChatPanel";
// // import AnalyzePanel from "./components/AnalyzePanel";
// // import RecommendPanel from "./components/RecommendPanel";
// // import SafeMapPanel from "./components/SafeMapPanel";

// // type Tab = "chat" | "analyze" | "recommend";

// // const TABS: {
// //   id: Tab;
// //   letter: string;
// //   title: string;
// //   subtitle: string;
// //   docket: string;
// // }[] = [
// //   {
// //     id: "chat",
// //     letter: "A",
// //     title: "Ask Counsel",
// //     subtitle: "RAG-grounded chat",
// //     docket: "Docket — Ask Counsel",
// //   },
// //   {
// //     id: "analyze",
// //     letter: "B",
// //     title: "Analyze",
// //     subtitle: "Contract review",
// //     docket: "Docket — Contract Analysis",
// //   },
// //   {
// //     id: "recommend",
// //     letter: "C",
// //     title: "Recommend",
// //     subtitle: "Statute lookup",
// //     docket: "Docket — Statute Recommendations",
// //   },
// //   { id: "safemap", letter: "D", title: "SafeMap", subtitle: "Crime heatmap", docket: "Docket — SafeMap" }
// // ];

// // export default function App() {
// //   const [tab, setTab] = useState<Tab>("chat");
// //   const active = TABS.find((t) => t.id === tab)!;

// //   return (
// //     <div className="app-shell">
// //       {/* Header */}
// //       <header className="app-header">
// //         <div className="app-header-inner">
// //           <div className="brand-row">
// //             <div className="brand-seal">⚖</div>
// //             <div>
// //               <h1 className="brand-title">Digital Lawyer</h1>
// //               <p className="brand-meta">
// //                 File No. 2026-0001 · RAG-Grounded Research Assistant
// //               </p>
// //             </div>
// //           </div>

// //           <div className="header-right">
// //             <span className="status-stamp">
// //               <span className="status-dot" />
// //               Live
// //             </span>
// //             <p className="stack-line"></p>
// //           </div>
// //         </div>
// //       </header>

// //       {/* Exhibit tabs */}
// //       <nav className="tab-row">
// //         {TABS.map((t) => (
// //           <button
// //             key={t.id}
// //             className={`tab-btn${tab === t.id ? " active" : ""}`}
// //             onClick={() => setTab(t.id)}
// //           >
// //             <span className="tab-letter">{t.letter}</span>
// //             <span className="tab-copy">
// //               <span className="tab-title">{t.title}</span>
// //               <span className="tab-subtitle">{t.subtitle}</span>
// //             </span>
// //           </button>
// //         ))}
// //       </nav>

// //       {/* Document panel */}
// //       <main className="main-content">
// //         <div className="main-inner">
// //           <div className="doc-panel">
// //             <div className="doc-panel-head">{active.docket}</div>
// //             <div className="doc-panel-body">
// //               {tab === "chat" && <ChatPanel />}
// //               {tab === "analyze" && <AnalyzePanel />}
// //               {tab === "recommend" && <RecommendPanel />}
// //               {tab === "safemap" && <SafeMapPanel />}
// //             </div>
// //           </div>
// //         </div>
// //       </main>

// //       <footer className="footer-strip">
// //         Get legal information a substitute for a licensed
// //         advocate · © 2026 Digital Lawyer
// //       </footer>
// //     </div>
// //   );
// // }






// import { useState } from "react";
// import ChatPanel from "./components/ChatPanel";
// import AnalyzePanel from "./components/AnalyzePanel";
// import RecommendPanel from "./components/RecommendPanel";
// import SafeMapPanel from "./components/SafeMapPanel";

// type Tab = "chat" | "analyze" | "recommend" | "safemap";

// const TABS: {
//   id: Tab;
//   letter: string;
//   title: string;
//   subtitle: string;
//   docket: string;
// }[] = [
//   {
//     id: "chat",
//     letter: "A",
//     title: "Ask Counsel",
//     subtitle: "RAG-grounded chat",
//     docket: "Docket — Ask Counsel",
//   },
//   {
//     id: "analyze",
//     letter: "B",
//     title: "Analyze",
//     subtitle: "Contract Review",
//     docket: "Docket — Contract Analysis",
//   },
//   {
//     id: "recommend",
//     letter: "C",
//     title: "Recommend",
//     subtitle: "Statute Lookup",
//     docket: "Docket — Statute Recommendations",
//   },
//   {
//     id: "safemap",
//     letter: "D",
//     title: "SafeMap",
//     subtitle: "Crime Heatmap",
//     docket: "Docket — SafeMap",
//   },
// ];

// export default function App() {
//   const [tab, setTab] = useState<Tab>("chat");

//   const active = TABS.find((t) => t.id === tab)!;

//   return (
//     <div className="app-shell">
//       {/* Header */}
//       <header className="app-header">
//         <div className="app-header-inner">
//           <div className="brand-row">
//             <div className="brand-seal">⚖️</div>

//             <div>
//               <h1 className="brand-title">Digital Lawyer</h1>
//               <p className="brand-meta">
//                 File No. 2026-0001 · RAG-Grounded Research Assistant
//               </p>
//             </div>
//           </div>

//           <div className="header-right">
//             <span className="status-stamp">
//               <span className="status-dot"></span>
//               Live
//             </span>

//             <p className="stack-line">
//               React • Flask • ChromaDB • Ollama
//             </p>
//           </div>
//         </div>
//       </header>

//       {/* Navigation Tabs */}
//       <nav className="tab-row">
//         {TABS.map((t) => (
//           <button
//             key={t.id}
//             className={`tab-btn ${tab === t.id ? "active" : ""}`}
//             onClick={() => setTab(t.id)}
//           >
//             <span className="tab-letter">{t.letter}</span>

//             <span className="tab-copy">
//               <span className="tab-title">{t.title}</span>
//               <span className="tab-subtitle">{t.subtitle}</span>
//             </span>
//           </button>
//         ))}
//       </nav>

//       {/* Main Document Panel */}
//       <main className="main-content">
//         <div className="main-inner">
//           <div className="doc-panel">
//             <div className="doc-panel-head">{active.docket}</div>

//             <div className="doc-panel-body">
//               {tab === "chat" && <ChatPanel />}
//               {tab === "analyze" && <AnalyzePanel />}
//               {tab === "recommend" && <RecommendPanel />}
//               {tab === "safemap" && <SafeMapPanel />}
//             </div>
//           </div>
//         </div>
//       </main>

//       {/* Footer */}
//       <footer className="footer-strip">
//         This application provides legal information only and is not a
//         substitute for advice from a licensed advocate · © 2026 Digital
//         Lawyer
//       </footer>
//     </div>
//   );
// }




import { useState } from "react";
import ChatPanel from "./components/ChatPanel";
import AnalyzePanel from "./components/AnalyzePanel";
import RecommendPanel from "./components/RecommendPanel";
import SafeMapPanel from "./components/SafeMapPanel";
import Dashboard from "./components/Dashboard";

type Tab = "chat" | "analyze" | "recommend" | "safemap" | "dashboard";

const TABS: {
  id: Tab;
  title: string;
  subtitle: string;
  headerTitle: string;
  icon: React.ReactNode;
}[] = [
  {
    id: "chat",
    title: "Ask Counsel",
    subtitle: "Chat Assistant",
    headerTitle: "Ask Counsel",
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        <line x1="8" y1="9" x2="16" y2="9" />
        <line x1="8" y1="13" x2="14" y2="13" />
      </svg>
    ),
  },
  {
    id: "analyze",
    title: "Analyze",
    subtitle: "Contract Review",
    headerTitle: "Contract Analysis",
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="16" y1="13" x2="8" y2="13" />
        <line x1="16" y1="17" x2="8" y2="17" />
      </svg>
    ),
  },
  {
    id: "recommend",
    title: "Recommend",
    subtitle: "Action Planner",
    headerTitle: "Legal Action Planner",
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
        <line x1="9" y1="7" x2="15" y2="7" />
        <line x1="9" y1="11" x2="13" y2="11" />
      </svg>
    ),
  },
  {
    id: "safemap",
    title: "SafeMap",
    subtitle: "Crime Heatmap",
    headerTitle: "SafeMap Crime Awareness",
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 22s-8-4.5-8-11.8A8 8 0 0 1 12 2a8 8 0 0 1 8 8.2c0 7.3-8 11.8-8 11.8z" />
        <circle cx="12" cy="10" r="3" />
      </svg>
    ),
  },
  {
    id: "dashboard",
    title: "Dashboard",
    subtitle: "Legal News",
    headerTitle: "Legal News Dashboard",
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect x="3" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="14" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" />
      </svg>
    ),
  },
];

export default function App() {
  const [tab, setTab] = useState<Tab>("chat");
  const [prefilledSituation, setPrefilledSituation] = useState("");

  const active = TABS.find((t) => t.id === tab)!;

  function handleNavigateToActionPlanner(situationText: string) {
    setPrefilledSituation(situationText);
    setTab("recommend");
  }

  function handleNavigateToChat() {
    setTab("chat");
  }

  return (
    <div className="app-shell">
      {/* Header */}
      <header className="app-header">
        <div className="app-header-inner">
          <div className="brand-row">
            <div className="brand-seal">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 3v18" />
                <path d="M5 8l7-5 7 5" />
                <path d="M4 14l3-6 3 6a3 3 0 0 1-6 0z" />
                <path d="M14 14l3-6 3 6a3 3 0 0 1-6 0z" />
              </svg>
            </div>
            <div>
              <h1 className="brand-title">Aadhira</h1>
              <p className="brand-meta">Your Legal Assistant</p>
            </div>
          </div>
          <div className="header-right">
            <span className="status-stamp">
              <span className="status-dot" />
              Live
            </span>
          </div>
        </div>
      </header>

      {/* Navigation tabs */}
      <nav className="tab-row" aria-label="Main Navigation">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`tab-btn${tab === t.id ? " active" : ""}`}
            onClick={() => setTab(t.id)}
          >
            <span className="tab-icon">{t.icon}</span>
            <span className="tab-copy">
              <span className="tab-title">{t.title}</span>
              <span className="tab-subtitle">{t.subtitle}</span>
            </span>
          </button>
        ))}
      </nav>

      {/* Main panel */}
      <main className="main-content">
        <div className="main-inner">
          <div className="doc-panel">
            {tab !== "chat" && <div className="doc-panel-head">{active.headerTitle}</div>}
            <div className={`doc-panel-body ${tab === "chat" ? "chat-panel-body" : ""}`}>
              {tab === "chat"      && <ChatPanel onNavigateToActionPlanner={handleNavigateToActionPlanner} />}
              {tab === "analyze"   && <AnalyzePanel />}
              {tab === "recommend" && <RecommendPanel initialSituation={prefilledSituation} onNavigateToChat={handleNavigateToChat} />}
              {tab === "safemap"   && <SafeMapPanel />}
              {tab === "dashboard" && <Dashboard />}
            </div>
          </div>
        </div>
      </main>

      <footer className="footer-strip">
        Get legal information — not a substitute for a licensed advocate · © 2026 Aadhira
      </footer>
    </div>
  );
}