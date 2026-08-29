export type Sentiment = "bullish" | "bearish" | "neutral" | "unclear";

export type InformationType =
  | "fact"
  | "news"
  | "opinion"
  | "prediction"
  | "rumor"
  | "speculation"
  | "analysis"
  | "other";

export type EvidenceQuality = "high" | "medium" | "low" | "unknown";

export type TimeHorizon = "short_term" | "medium_term" | "long_term" | "unknown";

export interface AggregatedSignal {
  ticker: string;
  company_name: string;
  sentiment: Sentiment;
  signal_strength: number;
  mentions: number;
  bullish_mentions: number;
  neutral_mentions: number;
  bearish_mentions: number;
}

export interface StockAnalysisItem {
  id: number;
  source: string;
  post_text: string;
  post_url: string | null;
  published_at: string;
  claim: string;
  sentiment: Sentiment;
  confidence: number;
  information_type: InformationType;
  evidence_quality: EvidenceQuality;
  time_horizon: TimeHorizon;
  potential_impact: string | null;
  reasoning: string | null;
  caveat: string | null;
}

export interface StockDetail extends AggregatedSignal {
  analyses: StockAnalysisItem[];
}

export interface Source {
  id: number;
  username: string;
  display_name: string | null;
  x_user_id: string | null;
  active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SourceCreate {
  username: string;
  display_name?: string | null;
  x_user_id?: string | null;
  active?: boolean;
}

export interface PostListItem {
  id: number;
  source: string;
  x_post_id: string;
  text: string;
  post_url: string | null;
  ticker: string | null;
  sentiment: Sentiment | null;
  confidence: number | null;
  published_at: string;
}

export interface PostListResponse {
  items: PostListItem[];
  total: number;
}

export interface PostAnalysisRead {
  id: number;
  ticker: string;
  company_name: string;
  sentiment: Sentiment;
  confidence: number;
  information_type: InformationType;
  evidence_quality: EvidenceQuality;
  time_horizon: TimeHorizon;
  claim: string;
  evidence_in_post: string | null;
  potential_impact: string | null;
  reasoning: string | null;
  caveat: string | null;
  created_at: string;
}

export interface PostDetail {
  id: number;
  source_id: number;
  x_post_id: string;
  text: string;
  post_url: string | null;
  published_at: string;
  collected_at: string;
  created_at: string;
  source: {
    id: number;
    username: string;
    display_name: string | null;
  };
  analyses: PostAnalysisRead[];
}

export interface CollectionRunSummary {
  sources_processed: number;
  posts_found: number;
  new_posts: number;
  relevant_posts: number;
  stock_analyses_created: number;
  failed: number;
  errors: string[];
}

export interface ApiErrorBody {
  detail: string | { detail: string; code: string };
}

export interface User {
  id: number;
  email: string;
  timezone: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface WatchlistItem {
  id: number;
  ticker: string;
  company_name: string | null;
  alert_threshold_pct: number;
  alert_volume_multiplier: number;
  gap_threshold_pct: number;
  enabled_sources: string[];
  active: boolean;
}

export interface WatchlistItemCreate {
  ticker: string;
  company_name?: string | null;
  alert_threshold_pct?: number;
  alert_volume_multiplier?: number;
  gap_threshold_pct?: number;
  enabled_sources?: string[];
  active?: boolean;
}

export interface WatchlistItemUpdate {
  company_name?: string | null;
  alert_threshold_pct?: number;
  alert_volume_multiplier?: number;
  gap_threshold_pct?: number;
  enabled_sources?: string[];
  active?: boolean;
}

export interface UserSettings {
  telegram_chat_id: string | null;
  digest_time: string;
  digest_enabled: boolean;
  anomaly_alerts_enabled: boolean;
}

export interface UserSettingsUpdate {
  telegram_chat_id?: string | null;
  digest_time?: string;
  digest_enabled?: boolean;
  anomaly_alerts_enabled?: boolean;
}

export interface DigestRun {
  id: number;
  started_at: string;
  completed_at: string | null;
  status: string;
  items_collected: number;
  syntheses_created: number;
  errors: string | null;
}

export interface StockSynthesis {
  ticker: string;
  digest_date: string;
  summary: string;
  short_view: string;
  long_view: string;
  thesis: string;
  thesis_delta: string | null;
}

export interface HistoryPoint {
  date: string;
  sentiment_score: number;
  mention_count: number;
  avg_importance: number;
  avg_daily_mentions?: number | null;
}

export interface SentimentHistory {
  ticker: string;
  days: number;
  points: HistoryPoint[];
}

export interface ThesisHistoryItem {
  digest_date: string;
  summary: string;
  thesis: string;
  thesis_delta: string | null;
}

export interface AnomalyEvent {
  id: number;
  ticker: string;
  trigger_type: string;
  severity: number;
  price_change_pct: number | null;
  volume_ratio: number | null;
  explanation: string;
  sources: string | null;
  detected_at: string;
}

export interface ItemScore {
  relevance: number;
  sentiment: string;
  importance: number;
  reasoning: string | null;
}

export interface FeedItem {
  id: number;
  source_type: string;
  ticker: string;
  title: string | null;
  body: string;
  url: string | null;
  published_at: string;
  score: ItemScore | null;
}
