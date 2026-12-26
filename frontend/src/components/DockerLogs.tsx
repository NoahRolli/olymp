import { useState, useEffect, useRef } from 'react'
import { useApi } from '../hooks/useApi'

interface Container {
  name: string
}

interface LogsResponse {
  name: string
  logs: string
}

const TAIL = 200

export function DockerLogs({ containers }: { containers: Container[] }) {
  const [selected, setSelected] = useState<string | null>(null)
  const preRef = useRef<HTMLPreElement>(null)
  const stick = useRef(true)

  useEffect(() => {
    if (!selected && containers.length > 0) {
      setSelected(containers[0].name)
    }
  }, [containers, selected])

  // Nur abfragen, wenn ein Container gewählt ist
  const endpoint = selected
    ? `/docker/logs?name=${encodeURIComponent(selected)}&tail=${TAIL}`
    : null
  const { data, error } = useApi<LogsResponse>(endpoint, 3000)

  useEffect(() => {
    stick.current = true
  }, [selected])

  useEffect(() => {
    const el = preRef.current
    if (el && stick.current) el.scrollTop = el.scrollHeight
  }, [data])

  function handleScroll() {
    const el = preRef.current
    if (!el) return
    stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 60
  }

  return (
    <div className="hud-card p-6">
        <div className="animate-fade-in">
          {containers.length === 0 ? (
            <p style={{ color: 'var(--color-text-muted)', fontSize: '0.8rem' }}>
              Keine Container aktiv
            </p>
          ) : (
            <>
              <div className="flex items-center justify-between flex-wrap gap-2" style={{ marginBottom: '0.75rem' }}>
                <div className="flex flex-wrap gap-2">
                  {containers.map((c) => (
                    <button
                      key={c.name}
                      onClick={() => setSelected(c.name)}
                      className={`hud-tab ${selected === c.name ? 'hud-tab-active' : ''}`}
                    >
                      {c.name}
                    </button>
                  ))}
                </div>
                {selected && (
                  <div className="flex items-center gap-2">
                    <div
                      className="w-2 h-2 rounded-full animate-glow-pulse"
                      style={{ background: 'var(--color-success)' }}
                    />
                    <span style={{ color: 'var(--color-text-muted)', fontSize: '0.7rem' }}>
                      auto-refresh · {TAIL} Zeilen
                    </span>
                  </div>
                )}
              </div>

              <pre
                ref={preRef}
                onScroll={handleScroll}
                className="font-mono rounded-md p-3"
                style={{
                  background: 'var(--color-bg-deep)',
                  color: 'var(--color-text-primary)',
                  fontSize: '0.8rem',
                  lineHeight: 1.5,
                  height: '60vh',
                  overflow: 'auto',
                  whiteSpace: 'pre-wrap',
                  overflowWrap: 'anywhere',
                  margin: 0,
                }}
              >
                {error
                  ? `Fehler: ${error}`
                  : !data
                  ? 'Lade Logs...'
                  : data.logs.trimEnd() || '(keine Logzeilen)'}
              </pre>
            </>
          )}
        </div>
    </div>
  )
}
