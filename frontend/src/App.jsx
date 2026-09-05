import { useEffect, useState } from "react";
import { checkHealth } from "./api";
import Dashboard from "./pages/Dashboard";
import ModelInsights from "./pages/ModelInsights";

const TABS = [
  { id: "dashboard", label: "Prediction console" },
  { id: "insights", label: "Model insights" },
];

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const [apiUp, setApiUp] = useState(null);

  useEffect(() => {
    let mounted = true;
    async function poll() {
      const ok = await checkHealth();
      if (mounted) setApiUp(ok);
    }
    poll();
    const id = setInterval(poll, 15000);
    return () => {
      mounted = false;
      clearInterval(id);
    };
  }, []);

  return (
    <div className="h-screen flex flex-col bg-base overflow-hidden">
      <header className="flex flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3 border-b border-line shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-7 h-7 rounded-md bg-gold/15 border border-gold/30 flex items-center justify-center shrink-0">
            <div className="w-2 h-2 rounded-full bg-gold" />
          </div>
          <div className="min-w-0">
            <div className="text-[13px] sm:text-[13.5px] font-medium text-ink leading-tight truncate">Withdrawal Prediction Console</div>
            <div className="text-[10px] sm:text-[10.5px] font-mono text-ink-faint leading-tight truncate">SIH26184 · Ministry of Home Affairs</div>
          </div>
        </div>

        <nav className="flex items-center gap-1 bg-panel border border-line rounded-lg p-1 order-3 sm:order-2 w-full sm:w-auto">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`flex-1 sm:flex-none text-[12px] sm:text-[12.5px] px-3 sm:px-3.5 py-1.5 rounded-md transition-colors ${
                tab === t.id ? "bg-panel-raised text-ink" : "text-ink-dim hover:text-ink"
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-2 text-[11px] sm:text-[11.5px] font-mono order-2 sm:order-3">
          <span
            className={`w-1.5 h-1.5 rounded-full shrink-0 ${
              apiUp === null ? "bg-ink-faint" : apiUp ? "bg-confirm" : "bg-risk"
            }`}
          />
          <span className="text-ink-faint hidden sm:inline">
            {apiUp === null ? "checking API…" : apiUp ? "API connected" : "API offline"}
          </span>
        </div>
      </header>

      <main className="flex-1 min-h-0 overflow-y-auto p-4 sm:p-5">
        {tab === "dashboard" ? <Dashboard /> : <ModelInsights />}
      </main>
    </div>
  );
}
