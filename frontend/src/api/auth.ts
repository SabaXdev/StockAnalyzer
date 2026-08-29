import { apiClient, setAuthToken } from "./client";
import type { TokenResponse, User } from "../types";

export async function register(email: string, password: string): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/api/auth/register", { email, password });
  setAuthToken(data.access_token);
  return data;
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/api/auth/login", { email, password });
  setAuthToken(data.access_token);
  return data;
}

export function logout(): void {
  setAuthToken(null);
}

export async function fetchCurrentUser(): Promise<User> {
  const { data } = await apiClient.get<User>("/api/auth/me");
  return data;
}
