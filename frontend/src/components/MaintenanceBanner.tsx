import { useApi } from '../hooks/useApi'

interface Maintenance {
  reboot_required: boolean
  updates: number
  security_updates: number
  checked_at: string | null
}

export function MaintenanceBanner() {
  const { data } = useApi<Maintenance>('/maintenance', 60000)

  if (!data) return null
  const reboot = data.reboot_required === true
  const updates = typeof data.updates === 'number' ? data.updates : 0
  const security = typeof data.security_updates === 'number' ? data.security_updates : 0
  if (!reboot && updates === 0) return null

  const messages: string[] = []
  if (reboot) messages.push('Neustart erforderlich')
  if (updates > 0) {
    const sec = security > 0 ? ` · ${security} Security` : ''
    messages.push(`${updates} Update${updates === 1 ? '' : 's'} verfügbar${sec}`)
  }

  const urgent = reboot || security > 0
  const color = urgent ? 'var(--color-danger)' : 'var(--color-accent)'

  return (
    <div
      className="px-6 py-3 flex items-center gap-3 animate-fade-in"
      style={{ borderBottom: `1px solid ${color}`, background: 'var(--color-bg-deep)' }}
    >
      <span
        className="w-2 h-2 rounded-full animate-glow-pulse"
        style={{ background: color, flexShrink: 0 }}
      />
      <span style={{ color, fontFamily: 'var(--font-heading)', fontSize: '0.75rem', letterSpacing: '0.1em' }}>
        WARTUNG
      </span>
      <span style={{ color: 'var(--color-text-muted)', fontSize: '0.8rem' }}>
        {messages.join('   ·   ')}
      </span>
    </div>
  )
}
