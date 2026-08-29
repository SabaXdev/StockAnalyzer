import type { ThesisHistoryItem } from "../types";

interface ThesisHistoryProps {
  items: ThesisHistoryItem[];
}

export function ThesisHistory({ items }: ThesisHistoryProps) {
  if (items.length === 0) {
    return null;
  }

  return (
    <div className="thesis-history">
      <h3>Thesis history</h3>
      <p className="helper-text">Daily AI synthesis snapshots for the last 90 days.</p>
      <ol className="thesis-timeline">
        {items.map((item) => (
          <li key={item.digest_date} className="thesis-timeline-item">
            <div className="thesis-timeline-date">{item.digest_date}</div>
            <p>{item.summary}</p>
            {item.thesis_delta ? (
              <p className="thesis-delta">
                <strong>Change:</strong> {item.thesis_delta}
              </p>
            ) : null}
          </li>
        ))}
      </ol>
    </div>
  );
}
