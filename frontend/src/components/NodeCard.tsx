// NodeCard — Kachel eines Servers auf der Übersicht. Antippen zeigt unten die Details.

interface Usage { total_bytes: number; used_bytes: number }
export interface NodeMetrics {
  cpu_percent: number
  cpu_count: number
  gpu_percent: number | null
  temperature_c: number | null
  memory: Usage
  disk: Usage
  vault?: Usage | null // nur Olymp: die Tresor-Platte
  uptime_seconds: number
  containers: { name: string; state: string; status: string; cpu_percent: number | null }[] | null
  processes: { name: string; cpu_percent: number }[] | null
}
export interface NodeInfo {
  name: string
  online: boolean
  last_seen: number | null
  metrics: NodeMetrics | null
}

const ROLES: Record<string, string> = {
  olymp: 'Dienste und Tresor',
  thoth: 'Sprache und KI-Modelle',
  talos: 'Home Assistant und Panel',
  aigis: 'VPN',
}

export const nodeTitle = (name: string) => name.charAt(0).toUpperCase() + name.slice(1)
const muted = { color: 'var(--color-text-muted)', fontSize: '0.875rem' }
const gb = (bytes: number) => {
  const n = bytes / 1024 ** 3
  return n.toLocaleString('de-CH', { maximumFractionDigits: n < 10 ? 1 : 0 })
}
const share = (u: Usage) => (u.total_bytes ? (u.used_bytes / u.total_bytes) * 100 : 0)

function Meter({ label, value, percent }: { label: string; value: string; percent: number }) {
  const color = percent > 90 ? 'var(--color-danger)'
    : percent > 80 ? 'var(--color-warning)' : null
  return (
    <span className="flex flex-col gap-1.5">
      <span className="flex justify-between gap-3" style={{ fontSize: '0.875rem', fontVariantNumeric: 'tabular-nums' }}>
        <span style={{ color: 'var(--color-text-muted)' }}>{label}</span>
        <span style={{ color: color ?? 'var(--color-text-primary)' }}>{value}</span>
      </span>
      <span className="block h-1.5" style={{ background: 'var(--color-border)' }}>
        <span className="block h-1.5 transition-all duration-500"
          style={{ width: `${Math.min(percent, 100)}%`, background: color ?? 'var(--color-primary)' }} />
      </span>
    </span>
  )
}

function Meters({ m }: { m: NodeMetrics }) {
  const of = (u: Usage) => `${gb(u.used_bytes)} von ${gb(u.total_bytes)} GB`
  return (
    <>
      <Meter label="CPU" value={`${Math.round(m.cpu_percent)} %`} percent={m.cpu_percent} />
      {m.gpu_percent !== null && (
        <Meter label="GPU" value={`${Math.round(m.gpu_percent)} %`} percent={m.gpu_percent} />
      )}
      <Meter label="RAM" value={of(m.memory)} percent={share(m.memory)} />
      <Meter label="Disk" value={of(m.disk)} percent={share(m.disk)} />
      {m.vault && <Meter label="Tresor" value={of(m.vault)} percent={share(m.vault)} />}
    </>
  )
}

export function NodeCard({ node, selected, onSelect }: {
  node: NodeInfo; selected: boolean; onSelect: () => void
}) {
  // Alte Werte nicht als aktuell zeigen
  const m = node.online ? node.metrics : null
  const seen = node.last_seen
    ? `Offline, zuletzt ${new Date(node.last_seen * 1000).toLocaleString('de-CH')}`
    : 'Offline'

  return (
    <button type="button" onClick={onSelect} aria-pressed={selected} className="hud-card nous-node">
      <span className="flex w-full items-start justify-between gap-3">
        <span>
          <span className="block" style={{ fontSize: '1.25rem', fontWeight: 600 }}>{nodeTitle(node.name)}</span>
          <span className="block" style={muted}>{ROLES[node.name] ?? 'Server'}</span>
        </span>
        {m?.temperature_c != null && (
          <span className="whitespace-nowrap" style={{ fontSize: '1.75rem', fontWeight: 600, lineHeight: 1.1, fontVariantNumeric: 'tabular-nums' }}>
            {Math.round(m.temperature_c)} °C
          </span>
        )}
      </span>
      {m ? <Meters m={m} /> : (
        <span style={{ color: 'var(--color-danger)', fontSize: '0.875rem' }}>{node.online ? 'Noch keine Werte' : seen}</span>
      )}
    </button>
  )
}
