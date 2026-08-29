import { apiClient } from "./client";
import type { UserSettings, UserSettingsUpdate } from "../types";

export async function fetchSettings(): Promise<UserSettings> {
  const { data } = await apiClient.get<UserSettings>("/api/settings");
  return data;
}

export async function updateSettings(payload: UserSettingsUpdate): Promise<UserSettings> {
  const { data } = await apiClient.patch<UserSettings>("/api/settings", payload);
  return data;
}
