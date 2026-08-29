import { FormEvent, useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../api/client";
import { fetchSettings, updateSettings } from "../api/settings";
import { ErrorBanner, LoadingState } from "../components/StatusMessages";
import type { UserSettings } from "../types";

export function SettingsPage() {
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSettings(await fetchSettings());
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!settings) return;
    setSaved(false);
    try {
      const updated = await updateSettings(settings);
      setSettings(updated);
      setSaved(true);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  if (loading || !settings) {
    return <LoadingState />;
  }

  return (
    <section className="page">
      <h2>Notification settings</h2>
      <p className="helper-text">
        Link Telegram by messaging your bot and pasting the chat ID here.
      </p>
      {error ? <ErrorBanner message={error} /> : null}
      {saved ? <div className="success-banner">Settings saved.</div> : null}
      <form className="form-card" onSubmit={(e) => void handleSubmit(e)}>
        <label>
          Telegram chat ID
          <input
            value={settings.telegram_chat_id ?? ""}
            onChange={(e) =>
              setSettings({ ...settings, telegram_chat_id: e.target.value || null })
            }
          />
        </label>
        <label>
          Digest time (HH:MM)
          <input
            value={settings.digest_time}
            onChange={(e) => setSettings({ ...settings, digest_time: e.target.value })}
            pattern="\d{2}:\d{2}"
          />
        </label>
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={settings.digest_enabled}
            onChange={(e) => setSettings({ ...settings, digest_enabled: e.target.checked })}
          />
          Morning digest enabled
        </label>
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={settings.anomaly_alerts_enabled}
            onChange={(e) =>
              setSettings({ ...settings, anomaly_alerts_enabled: e.target.checked })
            }
          />
          Instant anomaly alerts enabled
        </label>
        <button type="submit" className="primary-button">
          Save settings
        </button>
      </form>
    </section>
  );
}
