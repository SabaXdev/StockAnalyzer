import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getErrorMessage } from "../api/client";
import { fetchPosts } from "../api/posts";
import { Disclaimer } from "../components/Disclaimer";
import { SentimentBadge, formatDate } from "../components/SentimentBadge";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { PostListItem, Sentiment } from "../types";

const SENTIMENT_OPTIONS: Array<Sentiment | ""> = ["", "bullish", "bearish", "neutral", "unclear"];

export function PostsPage() {
  const [posts, setPosts] = useState<PostListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [ticker, setTicker] = useState("");
  const [sentiment, setSentiment] = useState<Sentiment | "">("");
  const [source, setSource] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPosts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchPosts({
        ticker: ticker.trim() || undefined,
        sentiment: sentiment || undefined,
        source: source.trim() || undefined,
        limit: 100,
      });
      setPosts(response.items);
      setTotal(response.total);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [sentiment, source, ticker]);

  useEffect(() => {
    void loadPosts();
  }, [loadPosts]);

  function handleFilter(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void loadPosts();
  }

  return (
    <section className="page">
      <Disclaimer />

      <div className="section-heading">
        <h2>Collected posts</h2>
        <p className="helper-text">Browse raw posts and the AI analysis attached to each one.</p>
      </div>

      <form className="filter-form" onSubmit={handleFilter}>
        <label>
          Ticker
          <input value={ticker} onChange={(event) => setTicker(event.target.value)} placeholder="NVDA" />
        </label>
        <label>
          Sentiment
          <select value={sentiment} onChange={(event) => setSentiment(event.target.value as Sentiment | "")}>
            {SENTIMENT_OPTIONS.map((option) => (
              <option key={option || "all"} value={option}>
                {option ? option.charAt(0).toUpperCase() + option.slice(1) : "All"}
              </option>
            ))}
          </select>
        </label>
        <label>
          Source
          <input value={source} onChange={(event) => setSource(event.target.value)} placeholder="@username" />
        </label>
        <button type="submit" className="primary-button">
          Apply filters
        </button>
      </form>

      {error ? <ErrorBanner message={error} /> : null}
      {loading ? <LoadingState /> : null}

      {!loading && posts.length === 0 ? <EmptyState message="No posts match the current filters." /> : null}

      {!loading && posts.length > 0 ? (
        <>
          <p className="helper-text">{total} post{total === 1 ? "" : "s"} found.</p>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Post</th>
                  <th>Ticker</th>
                  <th>Sentiment</th>
                  <th>Confidence</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {posts.map((post) => (
                  <tr key={post.id}>
                    <td>@{post.source}</td>
                    <td>
                      <Link to={`/posts/${post.id}`} className="text-link post-preview">
                        {post.text}
                      </Link>
                    </td>
                    <td>{post.ticker ?? "—"}</td>
                    <td>{post.sentiment ? <SentimentBadge sentiment={post.sentiment} /> : "—"}</td>
                    <td>{post.confidence ?? "—"}</td>
                    <td>{formatDate(post.published_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : null}
    </section>
  );
}
