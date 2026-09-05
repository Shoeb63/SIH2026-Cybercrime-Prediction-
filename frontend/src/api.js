const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

/**
 * Sends a raw complaint to the prediction engine and returns the full
 * prediction response (location, Golden Hour window, mule-network signal,
 * explanation, and top-3 alternate locations).
 */
export async function predictComplaint(complaint) {
  const res = await fetch(`${API_BASE}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(complaint),
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }

  return res.json();
}

export async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/health`, { signal: AbortSignal.timeout(3000) });
    return res.ok;
  } catch {
    return false;
  }
}
