// Sidebar — Navigation von Nous: Seiten, Zustand der Server, Theme, Abmelden

import { useTheme, THEMES } from '../hooks/useTheme'
import type { ThemeKey } from '../hooks/useTheme'

export const PAGES = {
  uebersicht: 'Übersicht',
  container: 'Container',
  logs: 'Logs',
  netzwerk: 'Netzwerk',
  inventar: 'Inventar',
  tresor: 'Tresor',
} as const
export type Page = keyof typeof PAGES

interface Props {
  page: Page
  onPage: (page: Page) => void
  offline: string[] | null // Namen der Server ohne Verbindung, null = noch unbekannt
  onLogout: () => void
}

export function Sidebar({ page, onPage, offline, onLogout }: Props) {
  const { theme, setTheme } = useTheme()
  const ok = offline?.length === 0
  const status = offline === null ? 'Wird geprüft …'
    : ok ? 'Alle Server online' : `Offline: ${offline.join(', ')}`

  return (
    <aside className="nous-side">
      <h1 className="hud-title text-2xl text-glow self-start">Nous</h1>

      <nav aria-label="Hauptnavigation">
        {(Object.keys(PAGES) as Page[]).map((key) => (
          <button key={key} type="button" className="nous-nav" onClick={() => onPage(key)}
            aria-current={page === key ? 'page' : undefined}>
            {PAGES[key]}
          </button>
        ))}
      </nav>

      <div className="mt-auto flex flex-col gap-4" style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem' }}>
        <p className="flex items-center gap-2.5" role="status">
          <span className="h-2 w-2 shrink-0 rounded-full"
            style={{ background: ok ? 'var(--color-success)' : offline ? 'var(--color-danger)' : 'var(--color-text-muted)' }} />
          {status}
        </p>
        <label className="flex items-center justify-between gap-3">
          Theme
          <select className="hud-input" style={{ width: 'auto', padding: '6px 8px', fontSize: '0.875rem' }} value={theme}
            onChange={(e) => setTheme(e.target.value as ThemeKey)}>
            {(Object.keys(THEMES) as ThemeKey[]).map((key) => <option key={key} value={key}>{THEMES[key]}</option>)}
          </select>
        </label>
        <button type="button" onClick={onLogout} className="hud-btn">Abmelden</button>
      </div>
    </aside>
  )
}
