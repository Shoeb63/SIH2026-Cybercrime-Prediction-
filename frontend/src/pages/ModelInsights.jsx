import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from "recharts";

const locationAccuracy = [
  { label: "Random\nbaseline", value: 6.7, fill: "#5b6178" },
  { label: "Top-1\naccuracy", value: 36.5, fill: "#d9a441" },
  { label: "Top-3\naccuracy", value: 61.5, fill: "#4e9e82" },
];

const timeAccuracy = [
  { label: "Baseline MAE\n(predict mean)", value: 10.7, fill: "#5b6178" },
  { label: "Model MAE", value: 7.7, fill: "#d9a441" },
];

const featureImportance = [
  { label: "Victim location", value: 48.9 },
  { label: "Fraud amount", value: 20.9 },
  { label: "Hour of day", value: 8.3 },
  { label: "Day of week", value: 5.6 },
  { label: "Fraud type", value: 4.0 },
];

function ChartCard({ title, note, children }) {
  return (
    <div className="bg-panel border border-line rounded-lg px-5 py-4 flex flex-col">
      <div className="text-[11px] font-mono text-ink-faint mb-3">{title}</div>
      <div className="flex-1 min-h-[180px]">{children}</div>
      {note && <p className="text-[11.5px] text-ink-faint mt-2 leading-relaxed">{note}</p>}
    </div>
  );
}

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-panel-raised border border-line rounded-md px-2.5 py-1.5 text-[12px] text-ink font-mono">
      {payload[0].value}{typeof payload[0].payload.suffix === "string" ? payload[0].payload.suffix : "%"}
    </div>
  );
}

export default function ModelInsights() {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 auto-rows-min">
      <div className="col-span-1 lg:col-span-2 bg-panel border border-line rounded-lg px-5 py-4">
        <div className="text-[11px] font-mono text-ink-faint mb-1">MODEL PERFORMANCE — HONEST NUMBERS</div>
        <p className="text-[13px] text-ink-dim leading-relaxed max-w-3xl">
          This predicts human criminal behaviour from a handful of features — genuinely hard, and
          no real deployed system claims near-perfect accuracy either. Every figure below is
          measured against a documented baseline, not presented in isolation.
        </p>
      </div>

      <ChartCard
        title="LOCATION PREDICTION — ACCURACY VS. RANDOM"
        note="15 possible hotspot zones. Top-3 accuracy means the correct zone appears in the model's top 3 ranked guesses."
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={locationAccuracy} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#262b3a" vertical={false} />
            <XAxis dataKey="label" tick={{ fill: "#969cad", fontSize: 11 }} axisLine={{ stroke: "#262b3a" }} tickLine={false} />
            <YAxis tick={{ fill: "#969cad", fontSize: 11 }} axisLine={false} tickLine={false} unit="%" />
            <Tooltip content={<CustomTooltip />} cursor={{ fill: "#1c202c" }} />
            <Bar dataKey="value" radius={[4, 4, 0, 0]}>
              {locationAccuracy.map((d, i) => <Cell key={i} fill={d.fill} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard
        title="GOLDEN HOUR — TIME PREDICTION ERROR (LOWER IS BETTER)"
        note="Mean Absolute Error in minutes. R² = 0.40 — the model explains 40% of the variance in time-to-cashout."
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={timeAccuracy} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#262b3a" vertical={false} />
            <XAxis dataKey="label" tick={{ fill: "#969cad", fontSize: 11 }} axisLine={{ stroke: "#262b3a" }} tickLine={false} />
            <YAxis tick={{ fill: "#969cad", fontSize: 11 }} axisLine={false} tickLine={false} unit=" min" />
            <Tooltip content={<CustomTooltip />} cursor={{ fill: "#1c202c" }} />
            <Bar dataKey="value" radius={[4, 4, 0, 0]}>
              {timeAccuracy.map((d, i) => <Cell key={i} fill={d.fill} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard
        title="WHAT DRIVES THE LOCATION PREDICTION"
        note="Feature importance from the trained Random Forest — victim location dominates, matching the real-world assumption that cash-out usually happens near the victim's regional corridor."
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={featureImportance} layout="vertical" margin={{ top: 8, right: 24, left: 8, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#262b3a" horizontal={false} />
            <XAxis type="number" tick={{ fill: "#969cad", fontSize: 11 }} axisLine={false} tickLine={false} unit="%" />
            <YAxis type="category" dataKey="label" tick={{ fill: "#c7cbd6", fontSize: 12 }} axisLine={false} tickLine={false} width={110} />
            <Tooltip content={<CustomTooltip />} cursor={{ fill: "#1c202c" }} />
            <Bar dataKey="value" radius={[0, 4, 4, 0]} fill="#5b8dbe" />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard
        title="MULE NETWORK DETECTION"
        note="Measured against 120 known mule accounts seeded in the training data. Detected via a bipartite account-hotspot graph (NetworkX), not a fixed blocklist."
      >
        <div className="h-full flex flex-col items-center justify-center gap-3">
          <div className="font-mono text-[44px] font-semibold text-confirm leading-none">98.3%</div>
          <div className="text-[12.5px] text-ink-dim">of true mule accounts correctly flagged</div>
          <div className="flex gap-6 mt-2 text-center">
            <div>
              <div className="font-mono text-[18px] text-ink">3,203</div>
              <div className="text-[10.5px] text-ink-faint">accounts tracked</div>
            </div>
            <div>
              <div className="font-mono text-[18px] text-ink">192</div>
              <div className="text-[10.5px] text-ink-faint">flagged multi-city</div>
            </div>
          </div>
        </div>
      </ChartCard>
    </div>
  );
}
