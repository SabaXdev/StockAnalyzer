import { apiClient } from "./client";
import type { AggregatedSignal, CollectionRunSummary } from "../types";

export async function fetchSignals(hours = 24, limit = 50): Promise<AggregatedSignal[]> {
  const response = await apiClient.get<AggregatedSignal[]>("/api/signals", {
    params: { hours, limit },
  });
  return response.data;
}

export async function runCollection(): Promise<CollectionRunSummary> {
  const response = await apiClient.post<CollectionRunSummary>("/api/collection/run");
  return response.data;
}
