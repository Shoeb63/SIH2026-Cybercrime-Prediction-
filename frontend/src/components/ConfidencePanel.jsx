function confidenceTier(score) {
  if (score >= 0.5) return { label: "High", color: "text-confirm", bar: "bg-confirm" };
  if (score >= 0.25) return { label: "Moderate", color: "text-gold", bar: "bg-gold" };
  return { label: "Low", color: "text-ink-dim", bar: "bg-ink-faint" };
}

export default function ConfidencePanel({ predictedLocation, alternateLocations }) {
  const top = confidenceTier(predictedLocation.confidence_score);

  return (
    <div>
      <div className="text-[11px] font-mono text-ink-faint mb-2">RANKED LOCATIONS</div>

      <div className="space-y-2">
        {alternateLocations.map((loc, i) => {
          const tier = confidenceTier(loc.confidence_score);
          const isTop = i === 0;
          return (
            <div
              key={loc.name}
              className={`flex items-center gap-3 rounded-md border px-3 py-2 ${
                isTop ? "border-gold/40 bg-gold/[0.06]" : "border-line bg-panel-raised"
              }`}
            >
              <div className="font-mono text-[11px] text-ink-faint w-4">{i + 1}</div>
              <div className="flex-1 min-w-0">
                <div className="text-[13px] text-ink truncate">{loc.name.replace(/_/g, " ")}</div>
                <div className="h-1 mt-1.5 rounded-full bg-line overflow-hidden">
                  <div
                    className={`h-full rounded-full ${tier.bar}`}
                    style={{ width: `${Math.max(4, loc.confidence_score * 100)}%` }}
                  />
                </div>
              </div>
              <div className={`font-mono text-[12px] ${tier.color} w-12 text-right`}>
                {(loc.confidence_score * 100).toFixed(1)}%
              </div>
            </div>
          );
        })}
      </div>

      <div className="text-[11.5px] text-ink-faint mt-2.5">
        Top prediction confidence: <span className={top.color}>{top.label.toLowerCase()}</span> — model surfaces the top 3 zones rather than a single guess.
      </div>
    </div>
  );
}
