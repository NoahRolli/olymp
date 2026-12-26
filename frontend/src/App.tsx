import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useApi } from './hooks/useApi'
import { useAuth } from './hooks/useAuth'
import { ThemeProvider, useTheme } from './hooks/useTheme'
import { DockerCard } from './components/DockerCard'
import { NetworkCard } from './components/NetworkCard'
import { FileManager } from './components/FileManager'
import { LoginScreen } from './components/LoginScreen'
import { TresorGate } from './components/TresorGate'
import { InventoryCard } from './components/InventoryCard'
import type { InventoryData } from './components/InventoryCard'
import { DockerLogs } from './components/DockerLogs'
import { MaintenanceBanner } from './components/MaintenanceBanner'
import { EosBackground } from './components/EosBackground'
import { Sidebar, PAGES } from './components/Sidebar'
import type { Page } from './components/Sidebar'
import { Overview } from './components/Overview'
import { nodeTitle } from './components/NodeCard'
import type { NodeInfo } from './components/NodeCard'
import { olympNode } from './utils/olympNode'
import type { Container, SystemData } from './utils/olympNode'

const SIDEBAR = 232 // px, gleicher Wert wie .nous-side in layout.css

// Seite steht in der Adresse (#logs): bleibt beim Neuladen, Zurück-Knopf funktioniert
function usePage(): [Page, (page: Page) => void] {
  const read = (): Page => {
    const key = location.hash.slice(1)
    return Object.hasOwn(PAGES, key) ? (key as Page) : 'uebersicht'
  }
  const [page, setPage] = useState<Page>(read)
  useEffect(() => {
    const update = () => setPage(read())
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  return [page, (next) => { location.hash = next }]
}

function Waiting({ failed }: { failed: boolean }) {
  return (
    <p style={{ color: failed ? 'var(--color-warning)' : 'var(--color-text-muted)' }}>
      {failed ? 'Die Daten sind gerade nicht erreichbar.' : 'Wird geladen …'}
    </p>
  )
}

function Dashboard({ auth }: { auth: ReturnType<typeof useAuth> }) {
  const [page, setPage] = usePage()
  const system = useApi<SystemData>('/system', 3000)
  const docker = useApi<{ containers?: Container[] }>('/docker', 5000)
  const network = useApi<{ interfaces?: Record<string, string> }>(page === 'netzwerk' ? '/network' : null, 10000)
  const inventory = useApi<InventoryData>(page === 'inventar' ? '/inventory' : null, 30000)
  const agents = useApi<{ nodes: NodeInfo[] }>('/nodes', 5000)

  const containers = docker.data?.containers ?? null
  const loading = (system.loading && !system.data) || (agents.loading && !agents.data)
  const others = (agents.data?.nodes ?? []).filter((n) => n.name !== 'olymp')
  const nodes = loading ? null
    : [...(system.data ? [olympNode(system.data, containers, system.error !== null)] : []), ...others]

  const content: Record<Page, () => ReactNode> = {
    uebersicht: () => <Overview nodes={nodes} />,
    container: () => (
      <div className="grid gap-6 lg:grid-cols-2 items-start">
        {containers ? <DockerCard title="Olymp" containers={containers} /> : <Waiting failed={!docker.loading} />}
        {others.map((n) => n.online && n.metrics?.containers && (
          <DockerCard key={n.name} title={nodeTitle(n.name)} containers={n.metrics.containers} />
        ))}
      </div>
    ),
    logs: () => (containers ? <DockerLogs containers={containers} /> : <Waiting failed={!docker.loading} />),
    netzwerk: () => (network.data?.interfaces
      ? <NetworkCard interfaces={network.data.interfaces} /> : <Waiting failed={network.error !== null} />),
    inventar: () => (inventory.data ? <InventoryCard data={inventory.data} /> : <Waiting failed={inventory.error !== null} />),
    tresor: () => (
      <TresorGate
        isTresorUnlocked={auth.isTresorUnlocked}
        tresorRemainingSeconds={auth.tresorRemainingSeconds}
        onUnlock={auth.unlockTresor}
        onLock={auth.lockTresor}
        error={auth.tresorError}
      >
        <FileManager />
      </TresorGate>
    ),
  }

  return (
    <div className="nous-shell hud-grid-bg">
      <Sidebar page={page} onPage={setPage} onLogout={auth.logout}
        offline={nodes && nodes.filter((n) => !n.online).map((n) => nodeTitle(n.name))} />
      <main className="nous-main">
        <div className="flex min-h-16 flex-wrap items-center justify-between gap-x-6 gap-y-4">
          <h1 className="hud-title text-3xl text-glow">{PAGES[page]}</h1>
          <MaintenanceBanner />
        </div>
        {content[page]()}
      </main>
    </div>
  )
}

function Root() {
  const auth = useAuth()
  const { theme } = useTheme()
  const inside = !auth.isLoading && auth.isAuthenticated
  return (
    <>
      {theme === 'eos' && <EosBackground sidebar={inside ? SIDEBAR : 0} />}
      {auth.isLoading ? (
        <div className="min-h-screen hud-grid-bg flex items-center justify-center">
          <p style={{ color: 'var(--color-text-muted)' }}>Verbindung wird geprüft …</p>
        </div>
      ) : inside ? <Dashboard auth={auth} /> : <LoginScreen onLogin={auth.login} error={auth.loginError} />}
    </>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <Root />
    </ThemeProvider>
  )
}
