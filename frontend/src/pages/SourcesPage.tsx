import { FormEvent, useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../api/client";
import { createSource, deactivateSource, fetchSources, updateSource } from "../api/sources";
import { Disclaimer } from "../components/Disclaimer";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { Source } from "../types";

export function SourcesPage() {
  const [sources, setSources] = useState<Source[]>([]);
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSources = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSources(await fetchSources());
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSources();
  }, [loadSources]);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!username.trim()) {
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await createSource({
        username: username.trim(),
        display_name: displayName.trim() || null,
      });
      setUsername("");
      setDisplayName("");
      await loadSources();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function toggleActive(source: Source) {
    setError(null);
    try {
      if (source.active) {
        await deactivateSource(source.id);
      } else {
        await updateSource(source.id, { active: true });
      }
      await loadSources();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  return (
    <section className="page">
      <Disclaimer />

      <div className="section-heading">
        <h2>Monitored sources</h2>
        <p className="helper-text">Add X accounts to collect and analyze their recent posts.</p>
      </div>

      <form className="inline-form" onSubmit={(event) => void handleCreate(event)}>
        <label>
          Username
          <input
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            placeholder="@example"
            required
          />
        </label>
        <label>
          Display name
          <input
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            placeholder="Optional"
          />
        </label>
        <button type="submit" className="primary-button" disabled={submitting}>
          Add source
        </button>
      </form>

      {error ? <ErrorBanner message={error} /> : null}
      {loading ? <LoadingState /> : null}

      {!loading && sources.length === 0 ? <EmptyState message="No sources configured yet." /> : null}

      {!loading && sources.length > 0 ? (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Username</th>
                <th>Display name</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((source) => (
                <tr key={source.id}>
                  <td>@{source.username}</td>
                  <td>{source.display_name ?? "—"}</td>
                  <td>{source.active ? "Active" : "Inactive"}</td>
                  <td>
                    <button type="button" className="secondary-button" onClick={() => void toggleActive(source)}>
                      {source.active ? "Deactivate" : "Reactivate"}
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
