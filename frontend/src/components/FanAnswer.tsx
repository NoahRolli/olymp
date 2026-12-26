export interface FanInfo {
  state: 'on' | 'off' | null
  since: number | null
  on_c: number
  off_c: number
  warning: boolean
  text: string
}

const LABEL = { on: 'Lüfter an', off: 'Lüfter aus' }

export function FanAnswer({ fan }: { fan: FanInfo }) {
  const color = fan.warning ? 'var(--color-warning)'
    : fan.state === 'on' ? 'var(--color-primary)' : 'var(--color-text-secondary)'
  const question = fan.state === 'on' ? 'Warum läuft der Lüfter?' : 'Was macht der Lüfter?'

  return (
    <div className="p-4 rounded-md space-y-2" style={{ background: 'var(--color-bg-deep)' }}>
      <div className="flex justify-between items-baseline gap-4" style={{ fontSize: '0.875rem' }}>
        <h3 style={{ color: 'var(--color-text-secondary)' }}>{question}</h3>
        <span style={{ color }}>
          {fan.state ? LABEL[fan.state] : 'Lüfter unbekannt'}
          {fan.since && ` seit ${new Date(fan.since * 1000).toLocaleTimeString('de-CH', { hour: '2-digit', minute: '2-digit' })}`}
        </span>
      </div>
      <p style={{ color: 'var(--color-text-primary)', fontSize: '1rem', lineHeight: 1.6, maxWidth: '70ch' }}>{fan.text}</p>
    </div>
  )
}
