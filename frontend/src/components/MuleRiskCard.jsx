export default function MuleRiskCard({ muleFlag, muleNetwork, destinationAccount }) {
  const flagged = muleFlag;

  return (
    <div>
      <div className="text-[11px] font-mono text-ink-faint mb-2">MULE NETWORK CHECK</div>

      <div
        className={`rounded-md border px-3.5 py-3 ${
          flagged ? "border-risk/40 bg-risk-bg" : "border-line bg-panel-raised"
        }`}
      >
        <div className="flex items-center justify-between mb-2">
          <span className="font-mono text-[11px] text-ink-dim truncate">{destinationAccount}</span>
          <span
            className={`text-[10.5px] font-medium px-2 py-0.5 rounded ${
              flagged ? "bg-risk/20 text-risk" : "bg-confirm/15 text-confirm"
            }`}
          >
            {flagged ? "FLAGGED" : "NO PRIOR RECORD"}
          </span>
        </div>

        {flagged ? (
          <div className="grid grid-cols-3 gap-2 mt-2.5 pt-2.5 border-t border-line/60">
            <Stat label="Prior cases" value={muleNetwork.prior_case_count} />
            <Stat label="Cities used" value={muleNetwork.distinct_hotspots_used} />
            <Stat label="Risk score" value={`${muleNetwork.network_risk_score}`} accent />
          </div>
        ) : (
          <p className="text-[12px] text-ink-dim leading-relaxed">
            This account has no prior appearance in the case history — first-time use, or newly created for this fraud.
          </p>
        )}
      </div>
    </div>
  );
}

function Stat({ label, value, accent }) {
  return (
    <div>
      <div className={`font-mono text-[17px] ${accent ? "text-risk" : "text-ink"}`}>{value}</div>
      <div className="text-[10px] text-ink-faint mt-0.5">{label}</div>
    </div>
  );
}
