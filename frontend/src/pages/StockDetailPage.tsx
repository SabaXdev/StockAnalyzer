import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getErrorMessage } from "../api/client";
import { fetchSynthesis } from "../api/digest";
import { fetchSentimentHistory, fetchThesisHistory } from "../api/history";
import { fetchStockDetail, fetchStockItems } from "../api/stocks";
import { AnalysisCard, SignalSummary } from "../components/AnalysisCard";
import { Disclaimer } from "../components/Disclaimer";
import { FeedItemCard } from "../components/FeedItemCard";
import { SentimentChart } from "../components/SentimentChart";
import { ThesisHistory } from "../components/ThesisHistory";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { FeedItem, SentimentHistory, StockDetail, StockSynthesis, ThesisHistoryItem } from "../types";

export function StockDetailPage() {
  const { ticker = "" } = useParams();
  const [detail, setDetail] = useState<StockDetail | null>(null);
  const [synthesis, setSynthesis] = useState<StockSynthesis | null>(null);
  const [feedItems, setFeedItems] = useState<FeedItem[]>([]);
  const [history, setHistory] = useState<SentimentHistory | null>(null);
  const [thesisHistory, setThesisHistory] = useState<ThesisHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ticker) {
      setError("Ticker is required.");
      setLoading(false);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      fetchStockDetail(ticker),
      fetchSynthesis(ticker).catch(() => null),
      fetchStockItems(ticker).catch(() => []),
      fetchSentimentHistory(ticker).catch(() => null),
      fetchThesisHistory(ticker).catch(() => []),
    ])
      .then(([stockDetail, synthesisData, items, historyData, thesisData]) => {
        if (!cancelled) {
          setDetail(stockDetail);
          setSynthesis(synthesisData);
          setFeedItems(items);
          setHistory(historyData);
          setThesisHistory(thesisData);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(getErrorMessage(err));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [ticker]);

  return (
    <section className="page">
      <Disclaimer />
      {loading ? <LoadingState /> : null}
      {error ? <ErrorBanner message={error} /> : null}

      {detail ? (
        <>
          {synthesis ? (
            <div className="synthesis-hero">
              <h2>{detail.ticker} — Daily synthesis</h2>
              <p>{synthesis.summary}</p>
              <div className="synthesis-grid">
                <div>
                  <h4>Short-term view</h4>
                  <p>{synthesis.short_view}</p>
                </div>
                <div>
                  <h4>Long-term view</h4>
                  <p>{synthesis.long_view}</p>
                </div>
              </div>
              {synthesis.thesis_delta ? (
                <p className="thesis-delta">
                  <strong>Vs yesterday:</strong> {synthesis.thesis_delta}
                </p>
              ) : null}
            </div>
          ) : null}

          {history && history.points.length > 0 ? <SentimentChart points={history.points} /> : null}

          <ThesisHistory items={thesisHistory} />

          <div className="section-heading">
            <h3>Multi-source feed</h3>
            <p className="helper-text">News, SEC, market data, and X — scored by AI Layer 1.</p>
          </div>
          {feedItems.length === 0 ? (
            <EmptyState message="No feed items yet. Run the daily digest to collect sources." />
          ) : (
            <div className="analysis-list">
              {feedItems.map((item) => (
                <FeedItemCard key={item.id} item={item} />
              ))}
            </div>
          )}

          <SignalSummary
            ticker={detail.ticker}
            companyName={detail.company_name}
            sentiment={detail.sentiment}
            signalStrength={detail.signal_strength}
            mentions={detail.mentions}
            bullishMentions={detail.bullish_mentions}
            neutralMentions={detail.neutral_mentions}
            bearishMentions={detail.bearish_mentions}
          />

          <div className="section-heading">
            <h3>X post analyses</h3>
            <p className="helper-text">Individual claims and AI impact assessments from monitored accounts.</p>
          </div>

          {detail.analyses.length === 0 ? (
            <EmptyState message="No X analyses found for this ticker in the selected window." />
          ) : (
            <div className="analysis-list">
              {detail.analyses.map((analysis) => (
                <AnalysisCard key={analysis.id} analysis={analysis} />
              ))}
            </div>
          )}
        </>
      ) : null}
    </section>
  );
}
