import type { HistoryPoint } from "../types";

interface SentimentChartProps {
  points: HistoryPoint[];
}

export function SentimentChart({ points }: SentimentChartProps) {
  if (points.length === 0) {
    return <p className="helper-text">No history data yet.</p>;
  }

  const maxMentions = Math.max(...points.map((p) => p.mention_count), 1);
  const spikeDays = points.filter(
    (p) => p.avg_daily_mentions != null && p.mention_count > p.avg_daily_mentions * 2,
  ).length;

  return (
    <div className="chart-panel">
      <h3>90-day sentiment &amp; mentions</h3>
      <div className="chart-bars">
        {points.map((point) => {
          const isSpike =
            point.avg_daily_mentions != null && point.mention_count > point.avg_daily_mentions * 2;
          const title = [
            `${point.date}: ${point.mention_count} mentions`,
            point.avg_daily_mentions != null
              ? `30-day avg ${point.avg_daily_mentions.toFixed(1)}`
              : null,
            `sentiment ${point.sentiment_score >= 0 ? "+" : ""}${point.sentiment_score.toFixed(2)}`,
          ]
            .filter(Boolean)
            .join(" · ");

          return (
            <div key={point.date} className="chart-bar-group" title={title}>
              <div
                className={`chart-bar mention-bar${isSpike ? " mention-spike" : ""}`}
                style={{ height: `${(point.mention_count / maxMentions) * 100}%` }}
              />
            <div
              className={`chart-bar sentiment-bar ${point.sentiment_score >= 0 ? "positive" : "negative"}`}
              style={{ height: `${Math.abs(point.sentiment_score) * 100}%` }}
            />
            <span className="chart-label">{point.date.slice(5)}</span>
          </div>
          );
        })}
      </div>
      <p className="helper-text">
        Taller blue bars = more mentions. Green/red = sentiment direction.
        {spikeDays > 0 ? ` ${spikeDays} day(s) exceeded 2× the 30-day mention average.` : ""}
      </p>
    </div>
  );
}
