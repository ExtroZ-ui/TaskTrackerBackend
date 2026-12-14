import { useCallback, useState } from "react"
import type { FormEvent } from "react"
import { ArrowLeft } from "lucide-react"
import { Link, useNavigate, useParams } from "react-router-dom"
import { ApiError, errorMessage } from "../api/client"
import { projectOptions, projectsApi } from "../api/projects"
import { tasksApi } from "../api/tasks"
import { userOptions } from "../api/users"
import { useNotification } from "../components/notifications"
import { ActionLink, Button, Failure, Input, Loading, Select, Textarea, statusNames, statusTransitions } from "../components/ui"
import { useRemote } from "../hooks/useRemote"
import type { Project, Status, Task, TaskFields, TaskWrite } from "../types"
import { NotFound } from "./Home"

export function recordId(id: string | undefined) {
  const parsed = Number(id)
  return id && /^\d+$/.test(id) && Number.isSafeInteger(parsed) && parsed > 0 ? parsed : undefined
}

function Back({ to, label }: { to: string; label: string }) {
  return <Link to={to} className="text-link back-link"><ArrowLeft size={15} aria-hidden />{label}</Link>
}

type Errors = Partial<Record<string, string>>

function reportFailure(error: unknown, notify: ReturnType<typeof useNotification>): Errors {
  const message = errorMessage(error)
  notify(message, "error")
  return error instanceof ApiError && error.field ? { [error.field]: message } : { general: message }
}

export function ProjectForm() {
  const { id } = useParams()
  const projectId = recordId(id)
  if (id && !projectId) return <NotFound />
  return <ProjectFormLoader key={projectId ?? "new"} id={projectId} />
}

function ProjectFormLoader({ id }: { id?: number }) {
  const data = useRemote(useCallback(signal => id ? projectsApi.getById(id, signal) : Promise.resolve(null), [id]))
  if (data.loading) return <Loading />
  if (data.error !== undefined) return <><Back to="/projects" label="К проектам" /><Failure error={data.error} onRetry={data.reload} /></>
  return <ProjectEditor project={data.data ?? undefined} />
}

function ProjectEditor({ project }: { project?: Project }) {
  const [name, setName] = useState(project?.name ?? "")
  const [description, setDescription] = useState(project?.description ?? "")
  const [manager, setManager] = useState("")
  const [errors, setErrors] = useState<Errors>({})
  const [busy, setBusy] = useState(false)
  const people = useRemote(useCallback(signal => project ? Promise.resolve([]) : userOptions(signal), [project]))
  const navigate = useNavigate()
  const notify = useNotification()

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    const next: Errors = {}
    if (!name.trim()) next.name = "Введите название проекта."
    if (!project && !manager) next.manager_id = "Выберите руководителя."
    setErrors(next)
    if (Object.keys(next).length) return
    const body = { name: name.trim(), description: description.trim() || null }
    setBusy(true)
    try {
      if (project) await projectsApi.update(project.project_id, body)
      else await projectsApi.create({ ...body, manager_id: Number(manager) })
      notify(project ? "Проект обновлён." : "Проект создан.")
      navigate("/projects")
    } catch (error) {
      setErrors(reportFailure(error, notify))
    } finally { setBusy(false) }
  }

  return <>
    <Back to="/projects" label="К проектам" />
    <div className="page-heading"><div><h1>{project ? "Редактировать проект" : "Новый проект"}</h1></div></div>
    <form className="panel form-panel form-stack" onSubmit={submit} noValidate aria-busy={busy}>
      {errors.general && <Failure error={new ApiError(errors.general)} />}
      <Input label="Название" required maxLength={120} value={name} onChange={event => setName(event.target.value)} error={errors.name} />
      <Textarea label="Описание" maxLength={10000} rows={4} value={description} onChange={event => setDescription(event.target.value)} />
      {!project && <>
        {people.error !== undefined && <Failure error={people.error} onRetry={people.reload} />}
        <Select label="Руководитель" required value={manager} onChange={event => setManager(event.target.value)} disabled={people.loading}
          error={errors.manager_id} hint={people.data?.length === 0 ? "Добавьте пользователя командой python -m app.demo в папке API." : undefined}>
          <option value="">{people.loading ? "Загрузка…" : "Выберите руководителя"}</option>
          {people.data?.map(user => <option key={user.user_id} value={user.user_id}>{user.full_name}</option>)}
        </Select>
      </>}
      <div className="form-actions"><Button type="submit" disabled={busy || (!project && people.loading)}>{busy ? "Сохранение…" : (project ? "Сохранить" : "Создать проект")}</Button>
        <ActionLink to="/projects" variant="secondary">Отмена</ActionLink></div>
    </form>
  </>
}

export function TaskForm() {
  const { id } = useParams()
  const taskId = recordId(id)
  if (id && !taskId) return <NotFound />
  return <TaskFormLoader key={taskId ?? "new"} id={taskId} />
}

function TaskFormLoader({ id }: { id?: number }) {
  const data = useRemote(useCallback(signal => id ? tasksApi.getById(id, signal) : Promise.resolve(null), [id]))
  if (data.loading) return <Loading />
  if (data.error !== undefined) return <><Back to="/tasks" label="К задачам" /><Failure error={data.error} onRetry={data.reload} /></>
  return <TaskEditor task={data.data ?? undefined} />
}

function TaskEditor({ task }: { task?: Task }) {
  const [title, setTitle] = useState(task?.title ?? "")
  const [description, setDescription] = useState(task?.description ?? "")
  const [due, setDue] = useState(task?.due_on ?? "")
  const [assignee, setAssignee] = useState(task?.assignee_id ? String(task.assignee_id) : "")
  const [projectId, setProjectId] = useState(task ? String(task.project_id) : "")
  const [author, setAuthor] = useState("")
  const [status, setStatus] = useState<Status>(task?.status_code ?? "new")
  const [errors, setErrors] = useState<Errors>({})
  const [busy, setBusy] = useState(false)
  const projects = useRemote(useCallback(signal => task ? Promise.resolve([]) : projectOptions(signal), [task]))
  const people = useRemote(useCallback(async signal => {
    if (!projectId) return { members: [], managers: [] }
    const id = Number(projectId)
    const [members, managers] = await Promise.all([userOptions(signal, id), task ? Promise.resolve([]) : userOptions(signal, id, "manager")])
    return { members, managers }
  }, [projectId, task]))
  const notify = useNotification()
  const navigate = useNavigate()

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    const next: Errors = {}
    if (!title.trim()) next.title = "Введите название задачи."
    if (!due || !/^\d{4}-\d{2}-\d{2}$/.test(due)) next.due_on = "Укажите срок выполнения."
    if (!task && !projectId) next.project_id = "Выберите проект."
    if (!task && !author) next.author_id = "Выберите автора задачи."
    if (status !== "new" && !assignee) next.assignee_id = "Для этого статуса нужен исполнитель."
    setErrors(next)
    if (Object.keys(next).length) return
    const values: TaskFields = { title: title.trim(), description: description.trim() || null, due_on: due, assignee_id: assignee ? Number(assignee) : null }
    setBusy(true)
    try {
      if (task) {
        const changes: Partial<TaskWrite> = {}
        if (values.title !== task.title) changes.title = values.title
        if (values.description !== task.description) changes.description = values.description
        if (values.due_on !== task.due_on) changes.due_on = values.due_on
        if (values.assignee_id !== task.assignee_id) changes.assignee_id = values.assignee_id
        if (status !== task.status_code) changes.status_code = status
        await tasksApi.update(task.task_id, changes)
      } else {
        await tasksApi.create({ ...values, project_id: Number(projectId), author_id: Number(author) })
      }
      notify(task ? "Задача обновлена." : "Задача создана.")
      navigate("/tasks")
    } catch (error) {
      setErrors(reportFailure(error, notify))
    } finally { setBusy(false) }
  }

  const storedAssignee = task?.assignee_id
  const unavailableAssignee = storedAssignee && people.data && !people.data.members.some(user => user.user_id === storedAssignee)
  return <>
    <Back to="/tasks" label="К задачам" />
    <div className="page-heading"><div><h1>{task ? "Редактировать задачу" : "Новая задача"}</h1></div></div>
    <form className="panel form-panel form-stack" onSubmit={submit} noValidate aria-busy={busy}>
      {errors.general && <Failure error={new ApiError(errors.general)} />}
      <Input label="Название" required maxLength={150} value={title} onChange={event => setTitle(event.target.value)} error={errors.title} />
      <Textarea label="Описание" maxLength={10000} rows={4} value={description} onChange={event => setDescription(event.target.value)} />
      {!task && <>
        {projects.error !== undefined && <Failure error={projects.error} onRetry={projects.reload} />}
        <Select label="Проект" required value={projectId} disabled={projects.loading} error={errors.project_id}
          hint={projects.data?.length === 0 ? "Сначала создайте проект." : undefined}
          onChange={event => { setProjectId(event.target.value); setAuthor(""); setAssignee("") }}>
          <option value="">{projects.loading ? "Загрузка…" : "Выберите проект"}</option>
          {projects.data?.map(project => <option key={project.project_id} value={project.project_id}>{project.name}</option>)}
        </Select>
        <Select label="Автор" required value={author} disabled={!projectId || people.loading} error={errors.author_id}
          onChange={event => setAuthor(event.target.value)}>
          <option value="">Выберите руководителя проекта</option>
          {people.data?.managers.map(user => <option key={user.user_id} value={user.user_id}>{user.full_name}</option>)}
        </Select>
      </>}
      {people.error !== undefined && <Failure error={people.error} onRetry={people.reload} />}
      <Select label="Исполнитель" value={assignee} disabled={!projectId || people.loading || people.error !== undefined}
        onChange={event => setAssignee(event.target.value)} error={errors.assignee_id}>
        <option value="">Не назначен</option>
        {unavailableAssignee && <option value={storedAssignee}>Пользователь #{storedAssignee}</option>}
        {people.data?.members.map(user => <option key={user.user_id} value={user.user_id}>{user.full_name}</option>)}
      </Select>
      <Input label="Срок" type="date" required value={due} onChange={event => setDue(event.target.value)} error={errors.due_on} />
      {task && <Select label="Статус" value={status} error={errors.status_code} onChange={event => setStatus(event.target.value as Status)}>
        {[task.status_code, ...statusTransitions[task.status_code]].map(code => <option key={code} value={code}>{statusNames[code]}</option>)}
      </Select>}
      <div className="form-actions"><Button type="submit" disabled={busy || projects.loading || people.loading}>{busy ? "Сохранение…" : (task ? "Сохранить" : "Создать задачу")}</Button>
        <ActionLink to="/tasks" variant="secondary">Отмена</ActionLink></div>
    </form>
  </>
}
