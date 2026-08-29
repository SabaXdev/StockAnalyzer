import { apiClient } from "./client";
import type { DigestRun, StockSynthesis } from "../types";

export async function fetchLatestDigest(): Promise<DigestRun | null> {
  const { data } = await apiClient.get<DigestRun | null>("/api/digest/latest");
  return data;
}

export async function fetchDigestRuns(limit = 20): Promise<DigestRun[]> {
  const { data } = await apiClient.get<DigestRun[]>("/api/digest/runs", { params: { limit } });
  return data;
}

export async function runDigest(): Promise<DigestRun> {
  const { data } = await apiClient.post<DigestRun>("/api/digest/run");
  return data;
}

export async function fetchSynthesis(ticker: string): Promise<StockSynthesis> {
  const { data } = await apiClient.get<StockSynthesis>(`/api/digest/synthesis/${ticker}`);
  return data;
}
