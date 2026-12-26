interface Container {
  name: string
  status: string
  state: string
  image?: string
}

export function DockerCard({ title, containers }: { title: string; containers: Container[] }) {
  return (
    <div className="hud-card p-6 space-y-4 animate-fade-in">
      <h2 className="hud-title text-sm" style={{ color: 'var(--color-primary)' }}>
        {title}
      </h2>

      {containers.length === 0 ? (
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.8rem' }}>
          Keine Container aktiv
        </p>
      ) : (
        <div className="space-y-3">
          {containers.map((c) => (
            <div
              key={c.name}
              className="flex items-center justify-between gap-4 p-3 rounded-md"
              style={{ background: 'var(--color-bg-deep)' }}
            >
              <div>
                <p className="font-mono text-sm" style={{ color: 'var(--color-text-primary)' }}>
                  {c.name}
                </p>
                {c.image && (
                  <p style={{ color: 'var(--color-text-muted)', fontSize: '0.75rem', overflowWrap: 'anywhere' }}>
                    {c.image}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-2 text-right">
                <div
                  className="shrink-0 w-2 h-2 rounded-full"
                  style={{
                    background: c.state === 'running'
                      ? 'var(--color-success)'
                      : 'var(--color-danger)',
                    boxShadow: c.state === 'running'
                      ? '0 0 8px var(--color-success)'
                      : 'none',
                  }}
                />
                <span style={{
                  color: c.state === 'running'
                    ? 'var(--color-success)'
                    : 'var(--color-text-muted)',
                  fontSize: '0.75rem',
                }}>
                  {c.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}