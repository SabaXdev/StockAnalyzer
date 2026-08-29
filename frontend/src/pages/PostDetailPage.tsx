import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getErrorMessage } from "../api/client";
import { fetchPost } from "../api/posts";
import { Disclaimer } from "../components/Disclaimer";
import { SentimentBadge, formatDate, formatLabel } from "../components/SentimentBadge";
import { ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { PostDetail } from "../types";

export function PostDetailPage() {
  const { postId = "" } = useParams();
  const [post, setPost] = useState<PostDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const id = Number(postId);
    if (!Number.isInteger(id) || id <= 0) {
      setError("Invalid post id.");
      setLoading(false);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    fetchPost(id)
      .then((data) => {
        if (!cancelled) {
          setPost(data);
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
  }, [postId]);

  return (
    <section className="page">
      <Disclaimer />
      {loading ? <LoadingState /> : null}
      {error ? <ErrorBanner message={error} /> : null}

      {post ? (
        <>
          <div className="section-heading">
            <h2>Post detail</h2>
            <Link to="/posts" className="text-link">
              Back to posts
            </Link>
          </div>

          <article className="post-detail-card">
            <div className="analysis-card-header">
              <div>
                <p className="meta-label">Source</p>
                <p>@{post.source.username}</p>
              </div>
              <span>{formatDate(post.published_at)}</span>
            </div>
            <p className="quote">{post.text}</p>
            {post.post_url ? (
              <a href={post.post_url} target="_blank" rel="noreferrer">
                View on X
              </a>
            ) : null}
          </article>

          <div className="section-heading">
            <h3>Analyses</h3>
          </div>

          <div className="analysis-list">
            {post.analyses.map((analysis) => (
              <article key={analysis.id} className="analysis-card">
                <div className="analysis-card-header">
                  <div>
                    <p className="meta-label">Company</p>
                    <p>
                      {analysis.ticker} · {analysis.company_name}
                    </p>
                  </div>
                  <SentimentBadge sentiment={analysis.sentiment} />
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
              </article>
            ))}
          </div>
        </>
      ) : null}
    </section>
  );
}
