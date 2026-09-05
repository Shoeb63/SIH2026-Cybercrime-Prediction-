import { useState } from "react";

const FRAUD_TYPES = [
  "UPI_phishing",
  "loan_app_fraud",
  "investment_scam",
  "KYC_OTP_fraud",
  "job_fraud",
  "sextortion",
  "fake_ecommerce",
  "SIM_swap_fraud",
];

const CHANNELS = ["WhatsApp", "Call", "SMS", "Email", "Fake_website"];

const CITIES = [
  "Lucknow", "Raebareli", "Delhi", "Noida", "Mumbai", "Bengaluru",
  "Kolkata", "Chennai", "Hyderabad", "Kanpur", "Ghaziabad",
];

const FIELD_LABEL = "block text-[11px] tracking-wide text-ink-dim mb-1.5";
const FIELD_BASE =
  "w-full bg-panel-raised border border-line rounded-md px-3 py-2.5 text-sm text-ink " +
  "focus:outline-none focus:border-gold/70 focus:ring-1 focus:ring-gold/30 transition-colors";

export default function ComplaintForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    fraud_type: FRAUD_TYPES[0],
    amount: "250000",
    victim_location: CITIES[0],
    destination_account: "ACC900007",
    channel: CHANNELS[0],
  });

  function update(key, value) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  function handleSubmit(e) {
    e.preventDefault();
    onSubmit({
      complaint_id: `C${Date.now().toString().slice(-6)}`,
      timestamp: new Date().toISOString(),
      fraud_type: form.fraud_type,
      amount: Number(form.amount),
      victim_location: form.victim_location,
      destination_account: form.destination_account.trim(),
      channel: form.channel,
    });
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <div>
        <div className="text-[11px] font-mono text-ink-faint mb-1">STEP 1</div>
        <h2 className="text-[15px] font-medium text-ink">Complaint intake</h2>
        <p className="text-[12.5px] text-ink-dim mt-1 leading-relaxed">
          Enter the details as they'd appear on an NCRP complaint. The engine predicts
          the withdrawal location and time window the moment you submit.
        </p>
      </div>

      <div>
        <label className={FIELD_LABEL}>Fraud type</label>
        <select
          className={FIELD_BASE}
          value={form.fraud_type}
          onChange={(e) => update("fraud_type", e.target.value)}
        >
          {FRAUD_TYPES.map((t) => (
            <option key={t} value={t}>{t.replace(/_/g, " ")}</option>
          ))}
        </select>
      </div>

      <div>
        <label className={FIELD_LABEL}>Amount involved (₹)</label>
        <input
          type="number"
          min="1"
          required
          className={FIELD_BASE}
          value={form.amount}
          onChange={(e) => update("amount", e.target.value)}
        />
      </div>

      <div>
        <label className={FIELD_LABEL}>Victim location</label>
        <select
          className={FIELD_BASE}
          value={form.victim_location}
          onChange={(e) => update("victim_location", e.target.value)}
        >
          {CITIES.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
      </div>

      <div>
        <label className={FIELD_LABEL}>Destination account / wallet ID</label>
        <input
          type="text"
          required
          className={`${FIELD_BASE} font-mono`}
          value={form.destination_account}
          onChange={(e) => update("destination_account", e.target.value)}
          placeholder="ACC900007"
        />
        <p className="text-[11px] text-ink-faint mt-1">
          Try <button type="button" className="underline decoration-dotted hover:text-gold" onClick={() => update("destination_account", "ACC900007")}>ACC900007</button> — a known high-reuse account in the training data.
        </p>
      </div>

      <div>
        <label className={FIELD_LABEL}>Contact channel</label>
        <div className="grid grid-cols-3 gap-2">
          {CHANNELS.map((c) => (
            <button
              type="button"
              key={c}
              onClick={() => update("channel", c)}
              className={`text-[12px] px-2 py-2 rounded-md border transition-colors ${
                form.channel === c
                  ? "border-gold/60 bg-gold/10 text-gold"
                  : "border-line bg-panel-raised text-ink-dim hover:text-ink"
              }`}
            >
              {c.replace("_", " ")}
            </button>
          ))}
        </div>
      </div>

      <button
        type="submit"
        disabled={loading}
        className="mt-2 w-full bg-gold text-base font-medium text-sm py-2.5 rounded-md
                   hover:brightness-110 active:brightness-95 disabled:opacity-50
                   disabled:cursor-not-allowed transition-all"
        style={{ color: "#15120a" }}
      >
        {loading ? "Analyzing…" : "Analyze complaint"}
      </button>
    </form>
  );
}
