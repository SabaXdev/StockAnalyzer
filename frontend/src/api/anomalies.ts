import { apiClient } from "./client";
import type { AnomalyEvent } from "../types";

export async function fetchAnomalies(limit = 50): Promise<AnomalyEvent[]> {
  const { data } = await apiClient.get<AnomalyEvent[]>("/api/anomalies", { params: { limit } });
  return data;
}

export async function runAnomalyCheck(): Promise<AnomalyEvent[]> {
  const { data } = await apiClient.post<AnomalyEvent[]>("/api/anomalies/check");
  return data;
}
