import { apiClient } from "./client";
import type { WatchlistItem, WatchlistItemCreate, WatchlistItemUpdate } from "../types";

export async function fetchWatchlist(): Promise<WatchlistItem[]> {
  const { data } = await apiClient.get<WatchlistItem[]>("/api/watchlist");
  return data;
}

export async function addWatchlistItem(payload: WatchlistItemCreate): Promise<WatchlistItem> {
  const { data } = await apiClient.post<WatchlistItem>("/api/watchlist", payload);
  return data;
}

export async function updateWatchlistItem(
  id: number,
  payload: WatchlistItemUpdate,
): Promise<WatchlistItem> {
  const { data } = await apiClient.patch<WatchlistItem>(`/api/watchlist/${id}`, payload);
  return data;
}

export async function deleteWatchlistItem(id: number): Promise<void> {
  await apiClient.delete(`/api/watchlist/${id}`);
}
