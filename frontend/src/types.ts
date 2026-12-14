export type Status = "new" | "in_progress" | "review" | "done"
export type MemberRole = "manager" | "member"

export interface ProjectWrite { name: string; description: string | null }
export interface ProjectCreate extends ProjectWrite { manager_id: number }
export interface Project extends ProjectWrite { project_id: number; created_at: string }

export interface TaskFields { title: string; description: string | null; due_on: string; assignee_id: number | null }
export interface TaskCreate extends TaskFields { project_id: number; author_id: number }
export interface TaskWrite extends TaskFields { status_code: Status }
export interface Task extends TaskWrite { task_id: number; project_id: number; author_id: number; created_at: string }

export interface UserOption { user_id: number; full_name: string }
export interface TaskComment { comment_id: number; task_id: number; author_id: number; body: string; created_at: string }
export interface TaskStatus { status_code: Status; name: string }
export interface StatusCount extends TaskStatus { total: number }
export interface TaskStats { total: number; sum_lead_time_days: number; avg_lead_time_days: number | null; by_status: StatusCount[] }
export interface ProjectRank { project_id: number; name: string; task_count: number; overdue_tasks: number }
export interface ProjectStats { project_id: number; name: string; total: number; sum_lead_time_days: number; avg_lead_time_days: number | null }

export interface Page<T> { items: T[]; total: number; page: number; per_page: number; total_pages: number }
export type SortOrder = "asc" | "desc"
export type ProjectSort = "project_id" | "name" | "created_at"
export type TaskSort = "task_id" | "title" | "due_on" | "status_code" | "assignee_id" | "created_at"
export type ListParams<S> = { page?: number; per_page?: number; sort_by?: S; sort_order?: SortOrder; search?: string; id_min?: number; id_max?: number }
export type ProjectParams = ListParams<ProjectSort> & { member_role?: MemberRole; member_id?: number; created_from?: string; created_to?: string }
export type TaskParams = ListParams<TaskSort> & { status_code?: Status; project_id?: number; assignee_id?: number; due_from?: string; due_to?: string }
export type CommentSort = "comment_id" | "task_id" | "author_id" | "created_at"
export type CommentParams = ListParams<CommentSort> & { project_id?: number; author_id?: number; task_id?: number; created_from?: string; created_to?: string }

export interface TaskEvent {
  event_id: number; task_id: number; kind: "status" | "assignee"; old_value: string | null
  new_value: string | null; note: string | null; created_at: string
}

export interface ApiErrorBody { detail: string; field?: string; error_code?: string }
