export default function ExplanationPanel({ explanation }) {
  return (
    <div>
      <div className="text-[11px] font-mono text-ink-faint mb-2">WHY THIS PREDICTION</div>
      <div className="rounded-md border border-line bg-panel-raised px-3.5 py-3 space-y-2.5">
        <p className="text-[13px] text-ink leading-relaxed">
          {explanation.location_reasoning}
        </p>
        <p className="text-[13px] text-ink leading-relaxed">
          {explanation.time_reasoning}
        </p>
        <div className="text-[10.5px] font-mono text-ink-faint pt-1.5 border-t border-line/60">
          SHAP-based reasoning · generated per prediction, not a fixed rule
        </div>
      </div>
    </div>
  );
}
