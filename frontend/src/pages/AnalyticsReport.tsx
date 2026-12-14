import { useCallback, useState } from "react"
import type { FormEvent } from "react"
import { Download } from "lucide-react"
import { reportsApi, saveDownload } from "../api/reports"
import type { ReportDates, ReportFormat } from "../api/reports"
import { tasksApi } from "../api/tasks"
import { reportNumber } from "../components/KPICard"
import { Button, dateLabel, Empty, Failure, Input, Loading, Table } from "../components/ui"
import { useRemote } from "../hooks/useRemote"

function quickDates(period: "last30" | "year"): ReportDates {
  const today = new Date()
  const end = today.toISOString().slice(0, 10)
  if (period === "year") return { date_from: `${today.getUTCFullYear()}-01-01`, date_to: end }
  const start = new Date(today)
  start.setUTCDate(start.getUTCDate() - 29)
  return { date_from: start.toISOString().slice(0, 10), date_to: end }
}

export function AnalyticsReport() {
  const [dates, setDates] = useState(() => quickDates("last30"))
  const [draft, setDraft] = useState(dates)
  const [fieldError, setFieldError] = useState("")
  const [exporting, setExporting] = useState<ReportFormat>()
  const [exportError, setExportError] = useState<{ kind: ReportFormat; error: unknown }>()
  const report = useRemote(useCallback(signal => reportsApi.analytics(dates, signal), [dates]))
  const projectStats = useRemote(tasksApi.byProject)

  function apply(event: FormEvent) {
    event.preventDefault()
    if (!draft.date_from || !draft.date_to || draft.date_from > draft.date_to) {
      setFieldError("Укажите обе даты. Конец периода должен быть не раньше начала.")
      return
    }
    setFieldError("")
    setExportError(undefined)
    setDates({ ...draft })
  }

  function preset(period: "last30" | "year") {
    const range = quickDates(period)
    setFieldError("")
    setExportError(undefined)
    setDraft(range)
    setDates(range)
  }

  async function download(kind: ReportFormat) {
    if (exporting) return
    setExporting(kind)
    setExportError(undefined)
    try {
      const file = await reportsApi.export(dates, kind)
      saveDownload(file, `tasks-by-status-${dates.date_from}_${dates.date_to}.${kind === "excel" ? "xlsx" : "csv"}`)
    } catch (error) {
      setExportError({ kind, error })
    } finally { setExporting(undefined) }
  }

  return <>
    <div className="page-heading"><div><h1>Отчёты</h1><p>Задачи за выбранный период и статистика проектов.</p></div></div>
    <section className="panel">
      <div className="panel-heading"><h2>Задачи по статусам</h2></div>
      <form className="report-filters" onSubmit={apply} noValidate>
        <Input label="Дата с" type="date" value={draft.date_from} onChange={event => setDraft(value => ({ ...value, date_from: event.target.value }))} />
        <Input label="Дата по" type="date" value={draft.date_to} error={fieldError || undefined}
          onChange={event => setDraft(value => ({ ...value, date_to: event.target.value }))} />
        <div className="report-actions"><Button type="submit">Применить</Button>
          <Button variant="secondary" onClick={() => preset("last30")}>Последние 30 дней</Button>
          <Button variant="secondary" onClick={() => preset("year")}>С начала года</Button></div>
      </form>
      {report.loading && <Loading />}
      {report.error !== undefined && <Failure error={report.error} onRetry={report.reload} />}
      {report.data && <>
        <div className="report-toolbar">
          <span role="status">{dateLabel(report.data.date_from)} — {dateLabel(report.data.date_to)} · Задач: {reportNumber(report.data.total_tasks)}</span>
          <div className="report-actions" aria-label="Экспорт">
            <Button variant="secondary" disabled={Boolean(exporting)} onClick={() => void download("csv")}><Download size={15} aria-hidden />{exporting === "csv" ? "Скачивание…" : "CSV"}</Button>
            <Button variant="secondary" disabled={Boolean(exporting)} onClick={() => void download("excel")}><Download size={15} aria-hidden />{exporting === "excel" ? "Скачивание…" : "Excel"}</Button>
          </div>
        </div>
        {exportError && <Failure error={exportError.error} onRetry={() => void download(exportError.kind)} />}
        {report.data.total_tasks ? <Table label="Задачи по статусам" rows={report.data.rows} keyOf={row => row.status_code} columns={[
          { key: "name", title: "Статус", render: row => row.name },
          { key: "total", title: "Количество", render: row => reportNumber(row.task_count) },
          { key: "share", title: "Доля", render: row => `${reportNumber(row.share_percent)} %` },
          { key: "avg", title: "Средний срок от создания до дедлайна", render: row => row.avg_planned_days == null ? "—" : `${reportNumber(row.avg_planned_days)} дн.` },
        ]} /> : <Empty title="За выбранный период задач нет"><Button variant="secondary" onClick={() => preset("year")}>Показать с начала года</Button></Empty>}
      </>}
    </section>
    <section className="panel">
      <div className="panel-heading"><h2>Статистика по проектам</h2></div>
      {projectStats.loading && <Loading />}
      {projectStats.error !== undefined && <Failure error={projectStats.error} onRetry={projectStats.reload} />}
      {projectStats.data && (projectStats.data.length ? <Table label="Статистика по проектам" rows={projectStats.data} keyOf={row => row.project_id} columns={[
        { key: "name", title: "Проект", render: row => row.name },
        { key: "total", title: "Всего задач", render: row => reportNumber(row.total) },
        { key: "sum", title: "Сумма дней до срока", render: row => reportNumber(row.sum_lead_time_days) },
        { key: "avg", title: "Среднее число дней до срока", render: row => reportNumber(row.avg_lead_time_days) },
      ]} /> : <Empty title="Проектов пока нет" />)}
    </section>
  </>
}
