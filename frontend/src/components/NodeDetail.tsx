// NodeDetail — Einzelheiten zum gewählten Server: Lüfter, Container, Prozesse, Laufzeit

import { FanAnswer } from './FanAnswer'
import type { FanInfo } from './FanAnswer'
import { nodeTitle } from './NodeCard'
import type { NodeInfo } from './NodeCard'

const TOP_CONTAINERS = 6
const muted = { color: 'var(--color-text-muted)', fontSize: '0.875rem' }

function uptime(seconds: number): string {
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const d = `${days} ${days === 1 ? 'Tag' : 'Tagen'}`
  const h = `${hours} ${hours === 1 ? 'Stunde' : 'Stunden'}`
  return days ? `Läuft seit ${d} und ${h}` : `Läuft seit ${h}`
}

function List({ title, items }: { title: string; items: { name: string; value: string }[] }) {
  return (
    <div className="min-w-0 flex-1 basis-72">
      <h3 className="mb-1.5" style={{ ...muted, fontWeight: 500 }}>{title}</h3>
      <ul>
        {items.map((i) => (
          <li key={i.name} className="flex justify-between gap-4 py-1.5" style={{ borderBottom: '1px solid var(--color-border)' }}>
            <span className="truncate">{i.name}</span>
            <span className="whitespace-nowrap" style={{ color: 'var(--color-text-muted)', fontVariantNumeric: 'tabular-nums' }}>{i.value}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function NodeDetail({ node, fan, note }: { node: NodeInfo; fan?: FanInfo | null; note?: string | null }) {
  const m = node.online ? node.metrics : null
  const running = m?.containers?.filter((c) => c.state === 'running') ?? []
  const stopped = m?.containers?.filter((c) => c.state !== 'running') ?? []
  const load = (p: number | null) => (p === null ? '–' : `${p.toFixed(1)} %`)

  return (
    <section className="hud-card flex flex-col gap-5 p-6" aria-label={`Details zu ${nodeTitle(node.name)}`}
      style={{ borderColor: 'var(--color-warning)' }}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h2 style={{ fontSize: '1.375rem', fontWeight: 600 }}>{nodeTitle(node.name)}</h2>
        <span style={muted}>{m ? uptime(m.uptime_seconds) : 'Offline, keine aktuellen Werte'}</span>
      </div>

      {fan && <FanAnswer fan={fan} />}
      {note && <p style={muted}>{note}</p>}

      {m && (
        <div className="flex flex-wrap gap-x-12 gap-y-6">
          {m.containers === null ? (
            <p style={{ color: 'var(--color-warning)' }}>Docker ist nicht lesbar.</p>
          ) : (
            <List title={`Container (${running.length} aktiv)`}
              items={running.slice(0, TOP_CONTAINERS).map((c) => ({
                name: c.name,
                // Olymp misst keine CPU pro Container, dort steht die Laufzeit
                value: c.cpu_percent === null ? c.status : load(c.cpu_percent),
              }))} />
          )}
          {m.processes && (
            <List title="Prozesse ausserhalb von Docker"
              items={m.processes.map((p) => ({ name: p.name, value: load(p.cpu_percent) }))} />
          )}
        </div>
      )}
      {stopped.length > 0 && (
        <p style={{ color: 'var(--color-warning)', fontSize: '0.875rem' }}>Gestoppt: {stopped.map((c) => c.name).join(', ')}</p>
      )}
    </section>
  )
}
