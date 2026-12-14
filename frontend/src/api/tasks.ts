import { client } from "./client"
import type { CommentParams, Page, ProjectRank, ProjectStats, Status, Task, TaskComment, TaskCreate, TaskEvent, TaskParams, TaskStats, TaskWrite } from "../types"

export const tasksApi = {
  getAll: (params: TaskParams, signal?: AbortSignal) =>
    client.get<Page<Task>>("/tasks/", { params, signal }).then(({ data }) => data),
  getById: (id: number, signal?: AbortSignal) =>
    client.get<Task>(`/tasks/${id}`, { signal }).then(({ data }) => data),
  create: (body: TaskCreate) => client.post<Task>("/tasks/", body).then(({ data }) => data),
  update: (id: number, body: Partial<TaskWrite>) => client.patch<Task>(`/tasks/${id}`, body).then(({ data }) => data),
  delete: (id: number) => client.delete<void>(`/tasks/${id}`),
  stats: (signal?: AbortSignal) => client.get<TaskStats>("/tasks/stats", { signal }).then(({ data }) => data),
  report: (signal?: AbortSignal) => client.get<ProjectRank[]>("/tasks/reports/top-projects", { signal }).then(({ data }) => data),
  byProject: (signal?: AbortSignal) => client.get<ProjectStats[]>("/tasks/stats/by-project", { signal }).then(({ data }) => data),
  comments: (id: number, page: number, signal?: AbortSignal) => client.get<Page<TaskComment>>("/comments/", {
    params: { task_id: id, page, per_page: 10, sort_by: "created_at", sort_order: "desc" }, signal,
  }).then(({ data }) => data),
  getComments: (params: CommentParams, signal?: AbortSignal) =>
    client.get<Page<TaskComment>>("/comments/", { params, signal }).then(({ data }) => data),
  transition: (id: number, body: { expected_status: Status; status_code: Status; note?: string }) =>
    client.post<Task>(`/tasks/${id}/transition`, body).then(({ data }) => data),
  reassign: (id: number, body: { expected_assignee_id: number | null; assignee_id: number | null; note?: string }) =>
    client.post<Task>(`/tasks/${id}/reassign`, body).then(({ data }) => data),
  history: (id: number, before?: number, signal?: AbortSignal) =>
    client.get<TaskEvent[]>(`/tasks/${id}/history`, { params: { before }, signal }).then(({ data }) => data),
}
