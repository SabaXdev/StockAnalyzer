import type { FeedItem } from "../types";

const SOURCE_LABELS: Record<string, string> = {
  x: "X / Twitter",
  news: "News",
  sec: "SEC filing",
  market: "Market data",
  ratings: "Ratings / earnings",
};

interface FeedItemCardProps {
  item: FeedItem;
}

export function FeedItemCard({ item }: FeedItemCardProps) {
  const label = SOURCE_LABELS[item.source_type] ?? item.source_type;
  return (
    <article className="analysis-card">
      <div className="analysis-card-header">
        <div>
          <p className="meta-label">{label}</p>
          <h4>{item.title ?? item.body.slice(0, 100)}</h4>
        </div>
        {item.score ? (
          <span className="helper-text">
            imp {item.score.importance}/10 · {item.score.sentiment}
          </span>
        ) : null}
      </div>
      <p className="analysis-section">{item.body.slice(0, 400)}{item.body.length > 400 ? "…" : ""}</p>
      <div className="analysis-footer">
        <span className="helper-text">{new Date(item.published_at).toLocaleString()}</span>
        {item.url ? (
          <a href={item.url} target="_blank" rel="noreferrer" className="text-link">
            Source
          </a>
        ) : null}
      </div>
    </article>
  );
}
