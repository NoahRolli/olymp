// Olymp meldet sich nicht per Agent, sondern über /system und /docker.
// Hier werden diese Werte in dieselbe Form gebracht wie bei den anderen Servern.

import type { NodeInfo } from '../components/NodeCard'

export interface SystemData {
  cpu_percent: number
  cpu_count: number
  memory: { total_gb: number; used_gb: number; percent: number }
  disk_root: { total_gb: number; used_gb: number; percent: number }
  disk_tresor: { total_gb: number; used_gb: number; percent: number } | null
  temperature_c: number | null
  uptime_seconds: number // Name täuscht: Zeitpunkt des Starts (Unix-Zeit)
}

export interface Container {
  name: string
  status: string
  state: string
  image: string
}

const usage = (u: { total_gb: number; used_gb: number }) => ({
  total_bytes: u.total_gb * 1024 ** 3,
  used_bytes: u.used_gb * 1024 ** 3,
})

// error: letzte Abfrage fehlgeschlagen, dann gelten die alten Werte nicht als aktuell
export function olympNode(system: SystemData, containers: Container[] | null, error: boolean): NodeInfo {
  return {
    name: 'olymp',
    online: !error,
    last_seen: null,
    metrics: {
      cpu_percent: system.cpu_percent,
      cpu_count: system.cpu_count,
      gpu_percent: null,
      temperature_c: system.temperature_c,
      memory: usage(system.memory),
      disk: usage(system.disk_root),
      vault: system.disk_tresor ? usage(system.disk_tresor) : null,
      uptime_seconds: Date.now() / 1000 - system.uptime_seconds,
      containers: containers?.map((c) => ({ ...c, cpu_percent: null })) ?? null,
      processes: null,
    },
  }
}
