/**
 * LoginScreen – Dashboard-Login (Stufe 1)
 * =========================================
 * Gleicher Aufbau wie die Login-Seite von Pallas (LoginPage.tsx):
 * nur die gemeinsamen HUD-Klassen aus index.css, keine eigenen Styles.
 */

import { useState, useRef } from "react";

interface LoginScreenProps {
  onLogin: (password: string) => Promise<boolean>;
  error: string | null;
}

export function LoginScreen({ onLogin, error }: LoginScreenProps) {
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!password || busy) return;
    setBusy(true);
    const success = await onLogin(password);
    setBusy(false);
    if (!success) {
      setPassword("");
      inputRef.current?.focus();
    }
  };

  return (
    <div
      className="min-h-screen flex items-center justify-center hud-grid-bg p-4"
      style={{ backgroundColor: "var(--color-bg-deep)" }}
    >
      <form onSubmit={handleSubmit} className="hud-card p-8 w-full max-w-sm animate-fade-in">
        <h1 className="hud-title text-2xl text-center mb-6" style={{ color: "var(--color-primary)" }}>
          NOUS
        </h1>

        <input
          ref={inputRef}
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Passwort"
          aria-label="Passwort"
          autoComplete="current-password"
          autoFocus
          className="hud-input w-full mb-4"
        />

        {error && (
          <p className="text-sm mb-4" role="alert" style={{ color: "var(--color-danger)" }}>
            {error}
          </p>
        )}

        <button type="submit" disabled={busy || !password} className="hud-btn hud-btn-primary w-full">
          {busy ? "..." : "Anmelden"}
        </button>
      </form>
    </div>
  );
}
