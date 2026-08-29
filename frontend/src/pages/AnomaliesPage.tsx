import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchAnomalies, runAnomalyCheck } from "../api/anomalies";
import { getErrorMessage } from "../api/client";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { AnomalyEvent } from "../types";

const TRIGGER_LABELS: Record<string, string> = {
  price_move: "Price move",
  volume_spike: "Volume spike",
  gap: "Opening gap",
  filing: "SEC filing",
  halt: "Trading halt",
};

export function AnomaliesPage() {
  const [events, setEvents] = useState<AnomalyEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setEvents(await fetchAnomalies());
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleCheckNow() {
    setRunning(true);
    setError(null);
    try {
      await runAnomalyCheck();
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="page">
      <div className="page-toolbar">
        <div>
          <h2>Anomaly alerts</h2>
          <p className="helper-text">
            Real-time price, volume, gap, and filing hits on your watchlist. The worker polls every 5
            minutes during market hours.
          </p>
        </div>
        <button type="button" className="primary-button" disabled={running} onClick={() => void handleCheckNow()}>
          {running ? "Checking..." : "Check now"}
        </button>
      </div>

      {error ? <ErrorBanner message={error} /> : null}
      {loading ? <LoadingState /> : null}

      {!loading && events.length === 0 ? (
        <EmptyState message="No anomalies detected for your watchlist yet." />
      ) : null}

      {!loading && events.length > 0 ? (
        <div className="analysis-list">
          {events.map((event) => (
            <article key={event.id} className="analysis-card">
              <div className="analysis-card-header">
                <div>
                  <p className="meta-label">{TRIGGER_LABELS[event.trigger_type] ?? event.trigger_type}</p>
                  <h3>
                    <Link to={`/stocks/${event.ticker}`} className="text-link">
                      {event.ticker}
                    </Link>
                    <span className="helper-text"> · severity {event.severity}/10</span>
                  </h3>
                </div>
                <span className="helper-text">{new Date(event.detected_at).toLocaleString()}</span>
              </div>
              {event.price_change_pct != null ? (
                <p className="helper-text">Price change: {event.price_change_pct > 0 ? "+" : ""}{event.price_change_pct}%</p>
              ) : null}
              {event.volume_ratio != null ? (
                <p className="helper-text">Volume ratio: {event.volume_ratio}x</p>
              ) : null}
              <p className="analysis-section">{event.explanation}</p>
              {event.sources ? <p className="helper-text">Sources: {event.sources}</p> : null}
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}
