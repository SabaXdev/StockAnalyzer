import { Link } from "react-router-dom";
import type { StockAnalysisItem } from "../types";
import { SentimentBadge, formatDate, formatLabel } from "./SentimentBadge";

interface AnalysisCardProps {
  analysis: StockAnalysisItem;
}

export function AnalysisCard({ analysis }: AnalysisCardProps) {
  return (
    <article className="analysis-card">
      <div className="analysis-card-header">
        <div>
          <p className="meta-label">Source</p>
          <p>@{analysis.source}</p>
        </div>
        <SentimentBadge sentiment={analysis.sentiment} />
      </div>

      <div className="analysis-section">
        <p className="meta-label">Original post</p>
        <p className="quote">{analysis.post_text}</p>
      </div>

      <div className="analysis-grid">
        <div>
          <p className="meta-label">Claim</p>
          <p>{analysis.claim}</p>
        </div>
        <div>
          <p className="meta-label">Confidence</p>
          <p>{analysis.confidence}%</p>
        </div>
        <div>
          <p className="meta-label">Evidence</p>
          <p>{formatLabel(analysis.evidence_quality)}</p>
        </div>
        <div>
          <p className="meta-label">Time horizon</p>
          <p>{formatLabel(analysis.time_horizon)}</p>
        </div>
      </div>

      {analysis.reasoning ? (
        <div className="analysis-section">
          <p className="meta-label">Reasoning</p>
          <p>{analysis.reasoning}</p>
        </div>
      ) : null}

      {analysis.caveat ? (
        <div className="analysis-section">
          <p className="meta-label">Caveat</p>
          <p>{analysis.caveat}</p>
        </div>
      ) : null}

      <div className="analysis-footer">
        <span>{formatDate(analysis.published_at)}</span>
        {analysis.post_url ? (
          <a href={analysis.post_url} target="_blank" rel="noreferrer">
            View on X
          </a>
        ) : null}
      </div>
    </article>
  );
}

interface SignalSummaryProps {
  ticker: string;
  companyName: string;
  sentiment: StockAnalysisItem["sentiment"];
  signalStrength: number;
  mentions: number;
  bullishMentions: number;
  neutralMentions: number;
  bearishMentions: number;
}

export function SignalSummary({
  ticker,
  companyName,
  sentiment,
  signalStrength,
  mentions,
  bullishMentions,
  neutralMentions,
  bearishMentions,
}: SignalSummaryProps) {
  return (
    <section className="signal-summary">
      <div>
        <p className="eyebrow">Current signal</p>
        <h2>
          {ticker} · {companyName}
        </h2>
      </div>
      <div className="signal-summary-grid">
        <div>
          <p className="meta-label">Direction</p>
          <SentimentBadge sentiment={sentiment} />
        </div>
        <div>
          <p className="meta-label">Signal strength</p>
          <p className="metric-value">{signalStrength}/100</p>
        </div>
        <div>
          <p className="meta-label">Recent mentions</p>
          <p className="metric-value">{mentions}</p>
        </div>
        <div>
          <p className="meta-label">Bullish</p>
          <p>{bullishMentions}</p>
        </div>
        <div>
          <p className="meta-label">Neutral</p>
          <p>{neutralMentions}</p>
        </div>
        <div>
          <p className="meta-label">Bearish</p>
          <p>{bearishMentions}</p>
        </div>
      </div>
      <p className="helper-text">
        Signal strength is a weighted roll-up of recent AI classifications, not a price forecast.
      </p>
      <Link to="/" className="text-link">
        Back to dashboard
      </Link>
    </section>
  );
}
