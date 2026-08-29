import { apiClient } from "./client";
import type { Source, SourceCreate } from "../types";

export async function fetchSources(active?: boolean): Promise<Source[]> {
  const response = await apiClient.get<Source[]>("/api/sources", {
    params: active === undefined ? undefined : { active },
  });
  return response.data;
}

export async function createSource(payload: SourceCreate): Promise<Source> {
  const response = await apiClient.post<Source>("/api/sources", payload);
  return response.data;
}

export async function updateSource(
  sourceId: number,
  payload: { display_name?: string | null; active?: boolean },
): Promise<Source> {
  const response = await apiClient.patch<Source>(`/api/sources/${sourceId}`, payload);
  return response.data;
}

export async function deactivateSource(sourceId: number): Promise<Source> {
  const response = await apiClient.delete<Source>(`/api/sources/${sourceId}`);
  return response.data;
}
