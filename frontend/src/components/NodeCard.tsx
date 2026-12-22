import { FanAnswer } from './FanAnswer'
import type { FanInfo } from './FanAnswer'

interface Usage { total_bytes: number; used_bytes: number }
interface NodeMetrics {
  cpu_percent: number
  cpu_count: number
  gpu_percent: number | null
  temperature_c: number | null
  memory: Usage
  disk: Usage
  uptime_seconds: number
  containers: { name: string; state: string; status: string; cpu_percent: number | null }[] | null
  processes: { name: string; cpu_percent: number }[]
}
export interface NodeInfo {
  name: string
  online: boolean
  last_seen: number | null
  metrics: NodeMetrics | null
}

const TOP_CONTAINERS = 5
const muted = { color: 'var(--color-text-muted)', fontSize: '0.7rem' }
const gb = (bytes: number) => (bytes / 1024 ** 3).toFixed(1)

function Meter({ label, value, percent }: { label: string; value: string; percent: number }) {
  const color = percent > 90 ? 'var(--color-danger)'
    : percent > 80 ? 'var(--color-warning)' : 'var(--color-primary)'
  return (
    <div className="space-y-2">
      <div className="flex justify-between items-baseline">
        <span style={{ color: 'var(--color-text-secondary)', fontSize: '0.75rem' }}>{label}</span>
        <span className="text-glow font-mono text-sm">{value}</span>
      </div>
      <div className="w-full h-2 rounded-full" style={{ background: 'var(--color-bg-deep)' }}>
        <div className="h-2 rounded-full transition-all duration-500"
          style={{ width: `${Math.min(percent, 100)}%`, background: color }} />
      </div>
    </div>
  )
}

function Load({ name, percent }: { name: string; percent: number | null }) {
  return (
    <li className="flex justify-between gap-3 font-mono" style={{ fontSize: '0.75rem' }}>
      <span className="truncate">{name}</span>
      <span style={{ color: 'var(--color-text-secondary)' }}>
        {percent === null ? '–' : `${percent.toFixed(1)}%`}
      </span>
    </li>
  )
}

function Metrics({ m }: { m: NodeMetrics }) {
  const running = m.containers?.filter((c) => c.state === 'running') ?? []
  const stopped = m.containers?.filter((c) => c.state !== 'running') ?? []
  const memory = (m.memory.used_bytes / m.memory.total_bytes) * 100
  const disk = (m.disk.used_bytes / m.disk.total_bytes) * 100

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      <div className="space-y-4">
        <Meter label={`CPU (${m.cpu_count} Threads)`} value={`${m.cpu_percent}%`} percent={m.cpu_percent} />
        {m.gpu_percent !== null && (
          <Meter label="GPU" value={`${m.gpu_percent}%`} percent={m.gpu_percent} />
        )}
        <Meter label="RAM" value={`${gb(m.memory.used_bytes)} / ${gb(m.memory.total_bytes)} GB`} percent={memory} />
        <Meter label="Disk" value={`${gb(m.disk.used_bytes)} / ${gb(m.disk.total_bytes)} GB`} percent={disk} />
      </div>

      <div className="space-y-2">
        <h3 style={{ color: 'var(--color-text-secondary)', fontSize: '0.75rem' }}>
          Container{m.containers && ` (${running.length} aktiv)`}
        </h3>
        {m.containers === null ? (
          <p style={{ color: 'var(--color-warning)', fontSize: '0.75rem' }}>Docker ist nicht lesbar.</p>
        ) : (
          <ul className="space-y-1">
            {running.slice(0, TOP_CONTAINERS).map((c) => (
              <Load key={c.name} name={c.name} percent={c.cpu_percent} />
            ))}
          </ul>
        )}
        {stopped.length > 0 && (
          <p style={muted}>Gestoppt: {stopped.map((c) => c.name).join(', ')}</p>
        )}
      </div>

      <div className="space-y-2">
        <h3 style={{ color: 'var(--color-text-secondary)', fontSize: '0.75rem' }}>Prozesse ausserhalb von Docker</h3>
        <ul className="space-y-1">
          {m.processes.map((p) => <Load key={p.name} name={p.name} percent={p.cpu_percent} />)}
        </ul>
        <p style={muted}>
          Läuft seit {Math.floor(m.uptime_seconds / 86400)}d {Math.floor((m.uptime_seconds % 86400) / 3600)}h
        </p>
      </div>
    </div>
  )
}

export function NodeCard({ node, fan }: { node: NodeInfo; fan?: FanInfo | null }) {
  const color = node.online ? 'var(--color-success)' : 'var(--color-danger)'
  const seen = node.last_seen
    ? `zuletzt ${new Date(node.last_seen * 1000).toLocaleString('de-CH')}`
    : 'noch nie gemeldet'
  const temperature = node.metrics?.temperature_c

  return (
    <section className="hud-card p-6 space-y-5 animate-fade-in">
      <div className="flex justify-between items-center gap-4">
        <h2 className="hud-title text-sm" style={{ color: 'var(--color-primary)' }}>{node.name}</h2>
        <div className="flex items-center gap-4">
          {node.online && temperature != null && (
            <span className="text-glow font-mono text-xl">{temperature.toFixed(1)}°C</span>
          )}
          <span className="flex items-center gap-2" style={{ color, fontSize: '0.75rem' }}>
            <span className="w-2 h-2 rounded-full" style={{ background: color }} />
            {node.online ? 'Online' : `Offline, ${seen}`}
          </span>
        </div>
      </div>

      {fan && <FanAnswer fan={fan} />}

      {/* Alte Werte nicht als aktuell zeigen */}
      {node.online && node.metrics && <Metrics m={node.metrics} />}
    </section>
  )
}
