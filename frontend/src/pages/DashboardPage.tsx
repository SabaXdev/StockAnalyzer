import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getErrorMessage } from "../api/client";
import { fetchLatestDigest, fetchDigestRuns, fetchSynthesis, runDigest } from "../api/digest";
import { fetchWatchlist } from "../api/watchlist";
import { Disclaimer } from "../components/Disclaimer";
import { DigestMonitor } from "../components/DigestMonitor";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { DigestRun, StockSynthesis, WatchlistItem } from "../types";

export function DashboardPage() {
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [syntheses, setSyntheses] = useState<Record<string, StockSynthesis>>({});
  const [digest, setDigest] = useState<DigestRun | null>(null);
  const [digestRuns, setDigestRuns] = useState<DigestRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [runMessage, setRunMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [watchlistData, digestData, runsData] = await Promise.all([
        fetchWatchlist(),
        fetchLatestDigest(),
        fetchDigestRuns(15),
      ]);
      setWatchlist(watchlistData);
      setDigest(digestData);
      setDigestRuns(runsData);

      const synthesisEntries = await Promise.all(
        watchlistData.map(async (item) => {
          try {
            const synthesis = await fetchSynthesis(item.ticker);
            return [item.ticker, synthesis] as const;
          } catch {
            return null;
          }
        }),
      );
      setSyntheses(Object.fromEntries(synthesisEntries.filter(Boolean) as [string, StockSynthesis][]));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleRunDigest() {
    setRunning(true);
    setRunMessage(null);
    setError(null);
    try {
      const result = await runDigest();
      setDigest(result);
      setRunMessage(`Digest ${result.status}: ${result.syntheses_created} syntheses created.`);
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="page">
      <Disclaimer />

      <div className="page-toolbar">
        <div>
          <h2>Daily intelligence dashboard</h2>
          <p className="helper-text">
            {digest
              ? `Last digest: ${digest.status} at ${new Date(digest.started_at).toLocaleString()}`
              : "No digest run yet. The worker runs pre-market automatically."}
          </p>
        </div>
        <button type="button" className="primary-button" disabled={running} onClick={() => void handleRunDigest()}>
          {running ? "Running digest..." : "Run digest now"}
        </button>
      </div>

      {runMessage ? <div className="success-banner">{runMessage}</div> : null}
      {error ? <ErrorBanner message={error} /> : null}
      {!loading ? <DigestMonitor runs={digestRuns} /> : null}
      {loading ? <LoadingState /> : null}

      {!loading && watchlist.length === 0 ? (
        <EmptyState message="Add tickers to your watchlist to scope digest and alerts." />
      ) : null}

      {!loading && watchlist.length > 0 ? (
        <div className="analysis-list">
          {watchlist.map((item) => {
            const synthesis = syntheses[item.ticker];
            return (
              <article key={item.id} className="synthesis-hero">
                <div className="analysis-card-header">
                  <h3>
                    <Link to={`/stocks/${item.ticker}`} className="text-link">
                      {item.ticker}
                    </Link>
                  </h3>
                  <span className="helper-text">Alert at ±{item.alert_threshold_pct}%</span>
                </div>
                {synthesis ? (
                  <>
                    <p>{synthesis.summary}</p>
                    <p className="helper-text">
                      Short: {synthesis.short_view.slice(0, 160)}
                      {synthesis.short_view.length > 160 ? "…" : ""}
                    </p>
                  </>
                ) : (
                  <p className="helper-text">No synthesis yet — run the daily digest.</p>
                )}
              </article>
            );
          })}
        </div>
      ) : null}
    </section>
  );
}
