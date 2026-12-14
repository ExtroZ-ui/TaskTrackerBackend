import { client } from "./client"

export type Period = "week" | "month" | "year"
export type ReportFormat = "csv" | "excel"
export interface ReportDates { date_from: string; date_to: string }
export interface DashboardKpi extends ReportDates {
  created_tasks: number; completed_tasks: number; avg_completion_days: number | null; new_projects: number
}
export interface TrendPoint { bucket: string; created_tasks: number; completed_tasks: number }
export interface Trend { granularity: "day" | "month"; points: TrendPoint[] }
export interface TopProject { project_id: number; name: string; task_count: number }
export interface StatusRow { status_code: string; name: string; task_count: number; share_percent: number; avg_planned_days: number | null }
export interface StatusReport extends ReportDates { total_tasks: number; rows: StatusRow[] }

export const reportsApi = {
  kpi: (period: Period, signal: AbortSignal) =>
    client.get<DashboardKpi>("/reports/dashboard/kpi", { params: { period }, signal }).then(({ data }) => data),
  trend: (period: Period, signal: AbortSignal) =>
    client.get<Trend>("/reports/dashboard/activity", { params: { period }, signal }).then(({ data }) => data),
  top: (period: Period, signal: AbortSignal) =>
    client.get<TopProject[]>("/reports/dashboard/top-projects", { params: { period, limit: 5 }, signal }).then(({ data }) => data),
  analytics: (params: ReportDates, signal: AbortSignal) =>
    client.get<StatusReport>("/reports/analytics/tasks-by-status", { params, signal }).then(({ data }) => data),
  export: (params: ReportDates, kind: ReportFormat) =>
    client.get<Blob>(`/reports/analytics/tasks-by-status/${kind}`, { params, responseType: "blob" }).then(({ data }) => data),
  taskPdf: (id: number) =>
    client.get<Blob>(`/reports/documents/tasks/${id}/pdf`, { responseType: "blob" }).then(({ data }) => data),
}

export function saveDownload(data: Blob, name: string) {
  const url = URL.createObjectURL(data)
  const link = document.createElement("a")
  link.href = url
  link.download = name
  document.body.append(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
