import { useState } from "react";
import { predictComplaint } from "../api";
import ComplaintForm from "../components/ComplaintForm";
import GoldenHourCountdown from "../components/GoldenHourCountdown";
import ConfidencePanel from "../components/ConfidencePanel";
import MuleRiskCard from "../components/MuleRiskCard";
import ExplanationPanel from "../components/ExplanationPanel";
import MapPanel from "../components/MapPanel";
import EmptyState from "../components/EmptyState";

export default function Dashboard() {
  const [result, setResult] = useState(null);
  const [submittedAccount, setSubmittedAccount] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(complaint) {
    setLoading(true);
    setError(null);
    try {
      const data = await predictComplaint(complaint);
      setResult(data);
      setSubmittedAccount(complaint.destination_account);
    } catch (err) {
      setError(
        err.message.includes("fetch")
          ? "Can't reach the prediction API. Is it running at localhost:8000?"
          : err.message
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-[340px_1fr] gap-5 h-full">
      {/* Left — intake form */}
      <div className="bg-panel border border-line rounded-lg p-5 md:overflow-y-auto">
        <ComplaintForm onSubmit={handleSubmit} loading={loading} />
        {error && (
          <div className="mt-4 text-[12px] text-risk bg-risk-bg border border-risk/30 rounded-md px-3 py-2.5 leading-relaxed">
            {error}
          </div>
        )}
      </div>

      {/* Right — results */}
      <div className="flex flex-col gap-4 min-h-0">
        {!result ? (
          <div className="flex-1 min-h-[240px] bg-panel border border-line rounded-lg">
            <EmptyState />
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-[1fr_1.3fr] gap-4">
              <div className="bg-panel border border-line rounded-lg px-5 py-4">
                <GoldenHourCountdown minutesLeft={result.time_left_minutes} key={result.case_id} />
              </div>
              <div className="bg-panel border border-line rounded-lg px-5 py-4">
                <ConfidencePanel
                  predictedLocation={result.predicted_location}
                  alternateLocations={result.alternate_locations}
                />
              </div>
            </div>

            <div className="bg-panel border border-line rounded-lg overflow-hidden flex-1 min-h-[260px]">
              <MapPanel
                predictedLocation={result.predicted_location}
                alternateLocations={result.alternate_locations}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="bg-panel border border-line rounded-lg px-5 py-4">
                <MuleRiskCard
                  muleFlag={result.mule_reuse_flag}
                  muleNetwork={result.explanation.mule_network}
                  destinationAccount={submittedAccount}
                />
              </div>
              <div className="bg-panel border border-line rounded-lg px-5 py-4">
                <ExplanationPanel explanation={result.explanation} />
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
