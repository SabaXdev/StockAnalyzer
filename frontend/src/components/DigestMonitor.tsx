import type { DigestRun } from "../types";

interface DigestMonitorProps {
  runs: DigestRun[];
}

function formatDuration(started: string, completed: string | null): string {
  if (!completed) {
    return "—";
  }
  const ms = new Date(completed).getTime() - new Date(started).getTime();
  if (ms < 1000) {
    return `${ms}ms`;
  }
  return `${(ms / 1000).toFixed(1)}s`;
}

function statusClass(status: string): string {
  if (status === "completed") {
    return "status-badge status-ok";
  }
  if (status === "failed") {
    return "status-badge status-error";
  }
  return "status-badge status-running";
}

export function DigestMonitor({ runs }: DigestMonitorProps) {
  if (runs.length === 0) {
    return (
      <div className="digest-monitor">
        <h3>Digest pipeline</h3>
        <p className="helper-text">No digest runs recorded yet.</p>
      </div>
    );
  }

  return (
    <div className="digest-monitor">
      <h3>Digest pipeline</h3>
      <p className="helper-text">Recent Loop 1 runs — collection, scoring, synthesis, Telegram.</p>
      <div className="digest-table-wrap">
        <table className="digest-table">
          <thead>
            <tr>
              <th>Started</th>
              <th>Status</th>
              <th>Duration</th>
              <th>Items</th>
              <th>Syntheses</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id}>
                <td>{new Date(run.started_at).toLocaleString()}</td>
                <td>
                  <span className={statusClass(run.status)}>{run.status}</span>
                </td>
                <td>{formatDuration(run.started_at, run.completed_at)}</td>
                <td>{run.items_collected}</td>
                <td>{run.syntheses_created}</td>
                <td className="digest-notes">
                  {run.errors ? (
                    <span className="digest-error" title={run.errors}>
                      {run.errors.slice(0, 80)}
                      {run.errors.length > 80 ? "…" : ""}
                    </span>
                  ) : (
                    <span className="helper-text">OK</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
