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

  const color = reboot || security > 0 ? 'var(--color-warning)' : 'var(--color-border)'

  return (
    <p role="status" className="px-5 py-3" style={{ border: `1px solid ${color}`, background: 'var(--color-bg-surface)', fontWeight: 500 }}>
      Olymp: {messages.join(' · ')}
    </p>
  )
}
