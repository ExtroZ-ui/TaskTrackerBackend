import { useCallback, useEffect, useState } from "react"
import type { ReactNode } from "react"
import { ArrowRight, Pencil, Plus, Trash2 } from "lucide-react"
import { Link } from "react-router-dom"
import { errorMessage } from "../api/client"
import { projectOptions, projectsApi } from "../api/projects"
import { tasksApi } from "../api/tasks"
import { userOptions } from "../api/users"
import { useAuth } from "../auth"
import { FiltersPanel } from "../components/FiltersPanel"
import type { FilterValues } from "../components/FiltersPanel"
import { useNotification } from "../components/notifications"
import { ActionLink, Button, Confirm, dateLabel, Empty, Failure, Loading, Pagination, Select, StatusTag, Table, statusNames } from "../components/ui"
import type { Column } from "../components/ui"
import { commonFilters, positiveId, useListFilters } from "../hooks/useListFilters"
import { useRemote } from "../hooks/useRemote"
import type { CommentParams, CommentSort, ListParams, MemberRole, Page, Project, ProjectSort, Status, Task, TaskComment, TaskSort } from "../types"

const pageSize = 10
type Actions<T> = (record: T) => ReactNode
type Options = { label: string; value: string }[]
type ExtraFilter = { key: string; label: string; all: string; options: Options }

function EntityList<T, S extends string>({ path, title, intro, newLabel, entity, keys, initialSort, allowedSort, load, remove, keyOf, nameOf, columns, fields, fromLabel, toLabel }: {
  path: string; title: string; intro: string; newLabel?: string; entity?: "проект" | "задачу"
  keys: readonly string[]; initialSort: S; allowedSort: readonly S[]
  load: (state: ListParams<S>, filters: FilterValues, signal: AbortSignal) => Promise<Page<T>>
  remove?: (id: number) => Promise<unknown>; keyOf: (record: T) => number; nameOf?: (record: T) => string
  columns: (actions: Actions<T>) => Column<T, S>[]
  fields: ExtraFilter[]; fromLabel: string; toLabel: string
}) {
  const { user } = useAuth()
  const canManage = user?.role !== "user"
  const filters = useListFilters(keys, initialSort, allowedSort)
  const { applied, page, field, order } = filters
  const [selected, setSelected] = useState<T>()
  const [busy, setBusy] = useState(false)
  const notify = useNotification()
  const remote = useRemote(useCallback(signal => load({
    page, per_page: pageSize, sort_by: field, sort_order: order, search: applied.search || undefined,
    id_min: positiveId(applied.id_min), id_max: positiveId(applied.id_max),
  }, applied, signal), [load, page, field, order, applied]))

  useEffect(() => {
    if (remote.error !== undefined) notify(errorMessage(remote.error), "error")
  }, [remote.error, notify])

  async function confirmDelete(record: T) {
    if (!remove) return
    setBusy(true)
    try {
      await remove(keyOf(record))
      notify(entity === "проект" ? "Проект удалён." : "Задача удалена.")
      if (page > 1 && remote.data?.items.length === 1) filters.goToPage(page - 1)
      else remote.reload()
    } catch (error) {
      notify(errorMessage(error), "error")
    } finally { setBusy(false); setSelected(undefined) }
  }

  const labels = { search: "Поиск", from: fromLabel, to: toLabel, id_min: "ID от", id_max: "ID до" }
  const chips = keys.filter(key => applied[key]).map(key => {
    const filter = fields.find(item => item.key === key)
    const value = filter?.options.find(option => option.value === applied[key])?.label ?? applied[key]
    return { key, caption: `${filter?.label ?? labels[key as keyof typeof labels]}: ${value}` }
  })

  return <>
    <div className="page-heading"><div><h1>{title}</h1><p>{intro}</p></div>
      {canManage && newLabel && <ActionLink to={path + "/new"}><Plus size={17} aria-hidden />{newLabel}</ActionLink>}
    </div>
    <div className="panel">
      <FiltersPanel values={filters.draft} errors={filters.errors} fromLabel={fromLabel} toLabel={toLabel}
        onChange={filters.change} onApply={event => { event.preventDefault(); filters.submit() }}
        onReset={filters.reset} chips={chips} onRemove={filters.remove}
        fields={fields.map(({ key, label, all, options }) => <Select key={key} label={label} value={filters.draft[key]}
          onChange={event => filters.change(key, event.target.value)}>
          <option value="">{all}</option>
          {filters.draft[key] && !options.some(option => option.value === filters.draft[key]) &&
            <option value={filters.draft[key]}>{filters.draft[key]}</option>}
          {options.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
        </Select>)} />
      {remote.loading && <Loading />}
      {remote.error !== undefined && <Failure error={remote.error} onRetry={remote.reload} />}
      {remote.data && <>
        {remote.data.items.length ? <Table label={title} rows={remote.data.items} keyOf={keyOf}
          sort={{ field, order }} onSort={filters.sort} columns={columns(record => canManage && remove &&
          <div className="row-actions">
            <ActionLink variant="secondary" to={`${path}/${keyOf(record)}/edit`}><Pencil size={14} aria-hidden /> Редактировать</ActionLink>
            <Button variant="secondary" onClick={() => setSelected(record)}><Trash2 size={14} aria-hidden /> Удалить</Button>
          </div>,
        )} /> : <Empty title="Записей не найдено">
          {chips.length > 0 ? <Button variant="secondary" onClick={filters.reset}>Показать все записи</Button>
            : page > 1 ? <Button variant="secondary" onClick={() => filters.goToPage(1)}>Первая страница</Button>
            : canManage && newLabel && <ActionLink variant="secondary" to={path + "/new"}>{newLabel}</ActionLink>}
        </Empty>}
        <Pagination data={remote.data} onPage={filters.goToPage} />
      </>}
    </div>
    {selected && nameOf && <Confirm title={`Удалить ${entity}?`} description={`Запись «${nameOf(selected)}» будет удалена из списка.`}
      busy={busy} onCancel={() => setSelected(undefined)} onConfirm={() => void confirmDelete(selected)} />}
  </>
}

const projectKeys = [...commonFilters, "role", "member"]
const projectSort: ProjectSort[] = ["project_id", "name", "created_at"]
const roleOptions = [{ value: "manager", label: "Руководитель" }, { value: "member", label: "Участник" }]
function loadProjects(state: ListParams<ProjectSort>, filters: FilterValues, signal: AbortSignal) {
  return projectsApi.getAll({ ...state, created_from: filters.from || undefined, created_to: filters.to || undefined,
    member_role: (filters.role || undefined) as MemberRole | undefined, member_id: positiveId(filters.member) }, signal)
}

export function Projects() {
  const people = useRemote(userOptions)
  return <EntityList path="/projects" title="Проекты" intro="Просматривайте проекты и переходите к их задачам."
    newLabel="Новый проект" entity="проект" keys={projectKeys} initialSort="project_id" allowedSort={projectSort} load={loadProjects}
    remove={projectsApi.delete} keyOf={row => row.project_id} nameOf={row => row.name}
    fromLabel="Создан с" toLabel="Создан по" fields={[
      { key: "member", label: "Участник", all: "Все участники", options: people.data?.map(user => ({ value: String(user.user_id), label: user.full_name })) ?? [] },
      { key: "role", label: "Роль", all: "Все роли", options: roleOptions },
    ]} columns={(actions): Column<Project, ProjectSort>[] => [
      { key: "id", title: "ID", sort: "project_id", render: row => row.project_id },
      { key: "name", title: "Проект", sort: "name", render: row => <>
        <Link className="record-link" to={`/tasks?project=${row.project_id}`}>{row.name}</Link>
        {row.description && <p className="description">{row.description}</p>}
      </> },
      { key: "created", title: "Создан", sort: "created_at", render: row => dateLabel(row.created_at) },
      { key: "tasks", title: "Задачи", render: row => <Link className="text-link" to={`/tasks?project=${row.project_id}`}>Открыть <ArrowRight size={14} aria-hidden /></Link> },
      { key: "actions", title: "Действия", render: actions },
    ]} />
}

const taskKeys = [...commonFilters, "project", "status", "assignee"]
const taskSort: TaskSort[] = ["task_id", "title", "due_on", "status_code", "assignee_id", "created_at"]
const statusOptions = Object.entries(statusNames).map(([value, label]) => ({ value, label }))
function loadTasks(state: ListParams<TaskSort>, filters: FilterValues, signal: AbortSignal) {
  return tasksApi.getAll({ ...state, due_from: filters.from || undefined, due_to: filters.to || undefined,
    project_id: positiveId(filters.project), assignee_id: positiveId(filters.assignee),
    status_code: (filters.status || undefined) as Status | undefined }, signal)
}

export function Tasks() {
  const projects = useRemote(projectOptions)
  const people = useRemote(userOptions)
  return <EntityList path="/tasks" title="Задачи" intro="Следите за сроками, статусами и исполнителями."
    newLabel="Новая задача" entity="задачу" keys={taskKeys} allowedSort={taskSort}
    initialSort="task_id" load={loadTasks} remove={tasksApi.delete} keyOf={row => row.task_id} nameOf={row => row.title}
    fromLabel="Срок с" toLabel="Срок по" fields={[
      { key: "project", label: "Проект", all: "Все проекты", options: projects.data?.map(project => ({ value: String(project.project_id), label: project.name })) ?? [] },
      { key: "status", label: "Статус", all: "Все статусы", options: statusOptions },
      { key: "assignee", label: "Исполнитель", all: "Любой", options: people.data?.map(user => ({ value: String(user.user_id), label: user.full_name })) ?? [] },
    ]} columns={(actions): Column<Task, TaskSort>[] => [
      { key: "id", title: "ID", sort: "task_id", render: row => row.task_id },
      { key: "title", title: "Задача", sort: "title", render: row => <Link className="record-link" to={`/tasks/${row.task_id}`}>{row.title}</Link> },
      { key: "project", title: "Проект", render: row => projects.data?.find(project => project.project_id === row.project_id)?.name ?? `#${row.project_id}` },
      { key: "status", title: "Статус", sort: "status_code", render: row => <StatusTag status={row.status_code} /> },
      { key: "due", title: "Срок", sort: "due_on", render: row => dateLabel(row.due_on) },
      { key: "assignee", title: "Исполнитель", sort: "assignee_id", render: row => row.assignee_id == null ? "—" : people.data?.find(user => user.user_id === row.assignee_id)?.full_name ?? `#${row.assignee_id}` },
      { key: "actions", title: "Действия", render: actions },
    ]} />
}

const commentKeys = [...commonFilters, "project", "author", "task"]
const commentSort: CommentSort[] = ["comment_id", "task_id", "author_id", "created_at"]
function loadComments(state: ListParams<CommentSort>, filters: FilterValues, signal: AbortSignal) {
  const params: CommentParams = { ...state, created_from: filters.from || undefined, created_to: filters.to || undefined,
    task_id: positiveId(filters.task), author_id: positiveId(filters.author), project_id: positiveId(filters.project) }
  return tasksApi.getComments(params, signal)
}

export function Comments() {
  const projects = useRemote(projectOptions)
  const authors = useRemote(userOptions)
  return <EntityList path="/comments" title="Комментарии" intro="Находите обсуждения задач и открывайте их карточки."
    keys={commentKeys} allowedSort={commentSort} initialSort="comment_id" load={loadComments} keyOf={row => row.comment_id}
    fromLabel="Создан с" toLabel="Создан по" fields={[
      { key: "project", label: "Проект", all: "Все проекты", options: projects.data?.map(project => ({ value: String(project.project_id), label: project.name })) ?? [] },
      { key: "author", label: "Автор", all: "Все авторы", options: authors.data?.map(user => ({ value: String(user.user_id), label: user.full_name })) ?? [] },
    ]} columns={(): Column<TaskComment, CommentSort>[] => [
      { key: "id", title: "ID", sort: "comment_id", render: row => row.comment_id },
      { key: "body", title: "Комментарий", render: row => row.body },
      { key: "task", title: "Задача", sort: "task_id", render: row => <Link className="record-link" to={`/tasks/${row.task_id}`}>#{row.task_id}</Link> },
      { key: "author", title: "Автор", sort: "author_id", render: row => authors.data?.find(user => user.user_id === row.author_id)?.full_name ?? `#${row.author_id}` },
      { key: "created", title: "Создан", sort: "created_at", render: row => dateLabel(row.created_at) },
    ]} />
}
