import { useEffect, useState } from 'react'
import { DEFAULT_ENGINE, api, engineUrl, setEngineUrl } from '@/lib/engine'

// Shows whether the engine on this computer answers, and lets the user change its address.
export function EngineStatus({ onChange }: { onChange: () => void }) {
  const [url, setUrl] = useState(engineUrl())
  const [ok, setOk] = useState<boolean | null>(null)
  const check = () => { setOk(null); api.ping().then(setOk).catch(() => setOk(false)) }
  useEffect(check, [])
  const save = () => { setEngineUrl(url || DEFAULT_ENGINE); check(); onChange() }
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <span className={`inline-block h-2.5 w-2.5 rounded-full ${ok === null ? 'bg-gray-400' : ok ? 'bg-green-500' : 'bg-red-500'}`} />
      <span>{ok === null ? 'Checking engine...' : ok ? 'Engine connected' : 'Engine not reachable'}</span>
      <input className="w-56 rounded-md border bg-background px-2 py-1" value={url} onChange={(e) => setUrl(e.target.value)} aria-label="Engine address" />
      <button className="rounded-md border px-3 py-1 hover:bg-muted" onClick={save}>Connect</button>
      {ok === false && (
        <span className="w-full text-xs text-muted-foreground">
          Start the engine (double-click start-engine.bat), make sure this page's address is in docker/.env,
          and click Allow if the browser asks to access devices on your network. Open this app in its own tab, not inside the Lovable editor.
        </span>
      )}
    </div>
  )
}
