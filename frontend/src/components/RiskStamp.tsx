// // interface RiskStampProps {
// //   level: "High" | "Medium" | "Low" | "None" | string;
// // }

// // const COLORS: Record<string, string> = {
// //   High: "#A5342E",
// //   Medium: "#9C7A3C",
// //   Low: "#2F6B4F",
// //   None: "#33465F",
// // };

// // export default function RiskStamp({ level }: RiskStampProps) {
// //   const color = COLORS[level] ?? COLORS.None;
// //   return (
// //     <span className="stamp" style={{ color }}>
// //       {level === "High" ? "⚠" : level === "Medium" ? "!" : level === "Low" ? "✓" : "–"} {level}
// //     </span>
// //   );
// // }


// interface RiskStampProps {
//   level: "High" | "Medium" | "Low" | "None" | string;
// }

// const CONFIG: Record<string, { color: string; icon: string }> = {
//   High: { color: "#A5342E", icon: "⚠" },
//   Medium: { color: "#9C7A3C", icon: "!" },
//   Low: { color: "#2F6B4F", icon: "✓" },
//   None: { color: "#33465F", icon: "–" },
// };

// export default function RiskStamp({ level }: RiskStampProps) {
//   const cfg = CONFIG[level] ?? CONFIG.None;
//   return (
//     <span
//       className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-sm border select-none -rotate-1"
//       style={{
//         color: cfg.color,
//         borderColor: cfg.color,
//         backgroundColor: `${cfg.color}14`,
//       }}
//     >
//       <span className="text-sm leading-none">{cfg.icon}</span>
//       {level}
//     </span>
//   );
// }

interface RiskStampProps {
  level: "High" | "Medium" | "Low" | "None" | string;
}

const CONFIG: Record<string, { color: string; icon: string }> = {
  High: { color: "#A5342E", icon: "⚠" },
  Medium: { color: "#9C7A3C", icon: "!" },
  Low: { color: "#2F6B4F", icon: "✓" },
  None: { color: "#33465F", icon: "–" },
};

export default function RiskStamp({ level }: RiskStampProps) {
  const cfg = CONFIG[level] ?? CONFIG.None;
  return (
    <span
      className="risk-stamp"
      style={{
        color: cfg.color,
        backgroundColor: `${cfg.color}14`,
      }}
    >
      <span>{cfg.icon}</span>
      {level}
    </span>
  );
}