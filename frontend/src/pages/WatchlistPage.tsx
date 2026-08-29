import { FormEvent, useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../api/client";
import { addWatchlistItem, deleteWatchlistItem, fetchWatchlist, updateWatchlistItem } from "../api/watchlist";
import { ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { WatchlistItem } from "../types";

export function WatchlistPage() {
  const [items, setItems] = useState<WatchlistItem[]>([]);
  const [ticker, setTicker] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setItems(await fetchWatchlist());
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleAdd(event: FormEvent) {
    event.preventDefault();
    if (!ticker.trim()) return;
    try {
      await addWatchlistItem({ ticker: ticker.trim().toUpperCase() });
      setTicker("");
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function handleThresholdChange(item: WatchlistItem, value: string) {
    const parsed = Number(value);
    if (Number.isNaN(parsed)) return;
    try {
      await updateWatchlistItem(item.id, { alert_threshold_pct: parsed });
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function handleRemove(id: number) {
    try {
      await deleteWatchlistItem(id);
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  return (
    <section className="page">
      <h2>Watchlist</h2>
      <p className="helper-text">Tickers you follow drive digest collection and anomaly alerts.</p>
      {error ? <ErrorBanner message={error} /> : null}
      <form className="inline-form" onSubmit={(e) => void handleAdd(e)}>
        <input
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder="e.g. AAPL"
          aria-label="Ticker symbol"
        />
        <button type="submit" className="primary-button">
          Add ticker
        </button>
      </form>
      {loading ? <LoadingState /> : null}
      {!loading && items.length === 0 ? <p className="helper-text">Your watchlist is empty.</p> : null}
      {!loading && items.length > 0 ? (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Ticker</th>
                <th>Price alert %</th>
                <th>Volume multiplier</th>
                <th>Sources</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td>{item.ticker}</td>
                  <td>
                    <input
                      type="number"
                      step="0.5"
                      defaultValue={item.alert_threshold_pct}
                      onBlur={(e) => void handleThresholdChange(item, e.target.value)}
                      className="compact-input"
                    />
                  </td>
                  <td>{item.alert_volume_multiplier}x</td>
                  <td>{item.enabled_sources.join(", ")}</td>
                  <td>
                    <button type="button" className="text-button" onClick={() => void handleRemove(item.id)}>
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}
