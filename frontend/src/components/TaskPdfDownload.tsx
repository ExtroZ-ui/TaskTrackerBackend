import { useState } from "react"
import { Download } from "lucide-react"
import { reportsApi, saveDownload } from "../api/reports"
import { Button, Failure } from "./ui"

export function TaskPdfDownload({ id }: { id: number }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>()

  async function download() {
    if (busy) return
    setBusy(true)
    setError(undefined)
    try { saveDownload(await reportsApi.taskPdf(id), `task-${id}.pdf`) }
    catch (problem) { setError(problem) }
    finally { setBusy(false) }
  }

  return <div className="pdf-controls">
    <Button variant="secondary" disabled={busy} onClick={() => void download()}>
      <Download size={16} aria-hidden />{busy ? "Подготовка PDF…" : "Скачать PDF"}
    </Button>
    {error !== undefined && <Failure error={error} onRetry={() => void download()} />}
  </div>
}
