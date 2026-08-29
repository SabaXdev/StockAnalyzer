import { apiClient } from "./client";
import type { FeedItem, StockDetail } from "../types";

export async function fetchStockDetail(ticker: string, hours = 24): Promise<StockDetail> {
  const { data } = await apiClient.get<StockDetail>(`/api/stocks/${encodeURIComponent(ticker)}`, {
    params: { hours },
  });
  return data;
}

export async function fetchStockItems(ticker: string, hours = 24): Promise<FeedItem[]> {
  const { data } = await apiClient.get<FeedItem[]>(`/api/stocks/${encodeURIComponent(ticker)}/items`, {
    params: { hours },
  });
  return data;
}
