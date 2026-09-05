import { useEffect, useState } from "react";

/**
 * The one bold, memorable element of the dashboard — a live countdown to
 * the predicted cash-out window. Ticks down in real seconds from the
 * model's minute-level prediction so it reads as an operational instrument,
 * not a static report figure.
 */
export default function GoldenHourCountdown({ minutesLeft }) {
  const [secondsLeft, setSecondsLeft] = useState(Math.max(0, minutesLeft) * 60);

  useEffect(() => {
    setSecondsLeft(Math.max(0, minutesLeft) * 60);
    const id = setInterval(() => {
      setSecondsLeft((s) => Math.max(0, s - 1));
    }, 1000);
    return () => clearInterval(id);
  }, [minutesLeft]);

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");
  const expired = secondsLeft <= 0;
  const urgent = secondsLeft > 0 && secondsLeft <= 600; // under 10 min

  return (
    <div className="flex flex-col items-start">
      <div className="text-[11px] font-mono text-ink-faint mb-1">GOLDEN HOUR WINDOW</div>
      <div
        className={`font-mono text-[52px] leading-none font-semibold tracking-tight tabular-nums ${
          expired ? "text-ink-faint" : urgent ? "text-risk" : "text-gold"
        }`}
      >
        {mm}:{ss}
      </div>
      <div className="text-[12px] text-ink-dim mt-1.5">
        {expired
          ? "Window likely closed — escalate for post-withdrawal trace"
          : urgent
          ? "Under 10 minutes — immediate action recommended"
          : "Minutes remaining before likely cash-out"}
      </div>
    </div>
  );
}
