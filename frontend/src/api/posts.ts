import { apiClient } from "./client";
import type { PostDetail, PostListResponse, Sentiment } from "../types";

export interface PostFilters {
  ticker?: string;
  sentiment?: Sentiment;
  source?: string;
  date_from?: string;
  date_to?: string;
  limit?: number;
  offset?: number;
}

export async function fetchPosts(filters: PostFilters = {}): Promise<PostListResponse> {
  const response = await apiClient.get<PostListResponse>("/api/posts", { params: filters });
  return response.data;
}

export async function fetchPost(postId: number): Promise<PostDetail> {
  const response = await apiClient.get<PostDetail>(`/api/posts/${postId}`);
  return response.data;
}
