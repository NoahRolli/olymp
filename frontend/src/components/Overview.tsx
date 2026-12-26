// Overview — Startseite: eine Kachel pro Server, darunter die Details zum gewählten

import { useState } from 'react'
import { useApi } from '../hooks/useApi'
import { NodeCard } from './NodeCard'
import type { NodeInfo } from './NodeCard'
import { NodeDetail } from './NodeDetail'
import type { FanInfo } from './FanAnswer'

function formatMaintenance(raw: string): string {
  const m = raw.match(/(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})/)
  return m ? `${m[3]}.${m[2]}.${m[1]} ${m[4]}:${m[5]}` : raw
}

export function Overview({ nodes }: { nodes: NodeInfo[] | null }) {
  const [picked, setPicked] = useState<string | null>(null)
  const { data: fan } = useApi<FanInfo>('/nodes/thoth/fan', 5000)
  const { data: maint } = useApi<{ last_upgrade?: string | null }>('/maintenance', 60000)

  if (!nodes) return <p style={{ color: 'var(--color-text-muted)' }}>Server werden geladen …</p>
  if (nodes.length === 0) return <p style={{ color: 'var(--color-warning)' }}>Kein Server hat Werte geliefert.</p>

  const selected = nodes.find((n) => n.name === picked) ?? nodes[0]
  const note = selected.name === 'olymp' && maint?.last_upgrade
    ? `Letzte Wartung: ${formatMaintenance(maint.last_upgrade)}` : null

  return (
    <>
      <div className="nous-nodes">
        {nodes.map((n) => (
          <NodeCard key={n.name} node={n} selected={n === selected} onSelect={() => setPicked(n.name)} />
        ))}
      </div>
      <NodeDetail node={selected} fan={selected.name === 'thoth' ? fan : null} note={note} />
    </>
  )
}
