import { apiClient } from "./client";
import type { AnomalyEvent, SentimentHistory, ThesisHistoryItem } from "../types";

export async function fetchSentimentHistory(
  ticker: string,
  days = 90,
): Promise<SentimentHistory> {
  const { data } = await apiClient.get<SentimentHistory>(`/api/history/${ticker}/sentiment`, {
    params: { days },
  });
  return data;
}

export async function fetchThesisHistory(ticker: string, days = 90): Promise<ThesisHistoryItem[]> {
  const { data } = await apiClient.get<ThesisHistoryItem[]>(`/api/history/${ticker}/thesis`, {
    params: { days },
  });
  return data;
}

export async function fetchAnomalies(limit = 50): Promise<AnomalyEvent[]> {
  const { data } = await apiClient.get<AnomalyEvent[]>("/api/anomalies", { params: { limit } });
  return data;
}
