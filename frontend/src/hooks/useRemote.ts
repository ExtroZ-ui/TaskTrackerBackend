import { useEffect, useState } from "react"

type Result<T> = { data?: T; error?: unknown; loading: boolean }

export function useRemote<T>(load: (signal: AbortSignal) => Promise<T>) {
  const [version, setVersion] = useState(0)
  const [result, setResult] = useState<{ load: typeof load; version: number; result: Result<T> }>()
  useEffect(() => {
    const request = new AbortController()
    load(request.signal).then(
      data => { if (!request.signal.aborted) setResult({ load, version, result: { data, loading: false } }) },
      error => { if (!request.signal.aborted) setResult({ load, version, result: { error, loading: false } }) },
    )
    return () => request.abort()
  }, [load, version])
  const value = result?.load === load && result.version === version ? result.result : { loading: true }
  return { ...value, reload: () => setVersion(v => v + 1) }
}
