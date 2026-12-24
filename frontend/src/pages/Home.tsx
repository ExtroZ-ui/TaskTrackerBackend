import { lazy, Suspense, useCallback, useState } from "react"
import { ArrowRight, CheckCircle2, Clock3, FolderKanban, Layers3, Plus } from "lucide-react"
import { Link } from "react-router-dom"
import { useAuth } from "../auth"
import { reportsApi } from "../api/reports"
import type { Period } from "../api/reports"
import { tasksApi } from "../api/tasks"
import { KPICard, reportNumber } from "../components/KPICard"
import { ActionLink, dateLabel, Empty, Failure, Loading, StatusTag, Table } from "../components/ui"
import { useRemote } from "../hooks/useRemote"
import type { Task } from "../types"

const periods = { week: "Неделя", month: "Месяц", year: "Год" } as const
const periodKeys = Object.keys(periods) as Period[]
const ActivityChart = lazy(() => import("../components/ActivityChart").then(module => ({ default: module.ActivityChart })))

function recentTasks(signal: AbortSignal) {
  return tasksApi.getAll({ page: 1, per_page: 5, sort_by: "created_at", sort_order: "desc" }, signal)
}

export function Home() {
  const { user } = useAuth()
  const canViewReports = user?.role !== "user"
  const [period, setPeriod] = useState<Period>("month")
  const dashboard = useRemote(useCallback(signal => canViewReports ? Promise.all([
    reportsApi.kpi(period, signal), reportsApi.trend(period, signal), reportsApi.top(period, signal),
  ]) : Promise.resolve(null), [period, canViewReports]))
  const recent = useRemote(recentTasks)
  const [stats, trend, top] = dashboard.data ?? []

  return <>
    <div className="page-heading">
      <div><h1>Обзор работы</h1>{stats && <p>{dateLabel(stats.date_from)} — {dateLabel(stats.date_to)}</p>}</div>
      {canViewReports && <ActionLink to="/tasks/new"><Plus size={17} aria-hidden /> Новая задача</ActionLink>}
    </div>
    {canViewReports && <div className="report-period" role="group" aria-label="Период дашборда">
      {periodKeys.map(key => <button key={key} type="button" aria-pressed={key === period} onClick={() => setPeriod(key)}>{periods[key]}</button>)}
    </div>}
    {canViewReports && dashboard.loading && <section className="panel"><Loading /></section>}
    {dashboard.error !== undefined && <Failure error={dashboard.error} onRetry={dashboard.reload} />}
    {stats && trend && top && <>
      <section className="metrics report-metrics" aria-label="Сводка по задачам">
        <KPICard label="Создано задач" value={stats.created_tasks} Icon={Layers3} />
        <KPICard label="Завершено задач" value={stats.completed_tasks} Icon={CheckCircle2} />
        <KPICard label="Среднее время до завершения" value={stats.avg_completion_days} unit="дн." Icon={Clock3} />
        <KPICard label="Создано проектов" value={stats.new_projects} Icon={FolderKanban} />
      </section>
      <div className="dashboard-reports">
        <section className="panel">
          <div className="panel-heading"><h2>Динамика задач</h2></div>
          {trend.points.some(point => point.created_tasks || point.completed_tasks)
            ? <Suspense fallback={<Loading />}><ActivityChart trend={trend} /></Suspense> : <Empty title="За этот период активности нет" />}
        </section>
        <section className="panel">
          <div className="panel-heading"><h2>Топ проектов</h2></div>
          {top.length ? <Table label="Топ проектов" rows={top} keyOf={row => row.project_id} columns={[
            { key: "name", title: "Проект", render: row => <Link className="record-link" to={`/tasks?project=${row.project_id}`}>{row.name}</Link> },
            { key: "count", title: "Создано задач", render: row => reportNumber(row.task_count) },
          ]} /> : <Empty title="За этот период задач нет" />}
        </section>
      </div>
    </>}
    <section className="panel dashboard-recent">
      <div className="panel-heading"><h2>Последние задачи</h2><Link className="text-link" to="/tasks">Все задачи <ArrowRight size={15} aria-hidden /></Link></div>
      {recent.loading && <Loading />}
      {recent.error !== undefined && <Failure error={recent.error} onRetry={recent.reload} />}
      {recent.data && (recent.data.items.length ? <Table<Task, string> label="Последние задачи" rows={recent.data.items} keyOf={task => task.task_id} columns={[
        { key: "title", title: "Задача", render: task => <Link className="record-link" to={`/tasks/${task.task_id}`}>{task.title}</Link> },
        { key: "status", title: "Статус", render: task => <StatusTag status={task.status_code} /> },
        { key: "due", title: "Срок", render: task => dateLabel(task.due_on) },
      ]} /> : <Empty title="Задач пока нет"><Link className="text-link" to="/projects">Перейти к проектам <ArrowRight size={14} aria-hidden /></Link></Empty>)}
    </section>
  </>
}

export function NotFound() {
  return <div className="panel"><Empty title="404 — страница не найдена"><ActionLink to="/">Вернуться к обзору</ActionLink></Empty></div>
}
