import { useCallback, useState } from "react"
import type { FormEvent } from "react"
import { ApiError, errorMessage } from "../api/client"
import { tasksApi } from "../api/tasks"
import { userOptions } from "../api/users"
import { useRemote } from "../hooks/useRemote"
import type { Status, Task, UserOption } from "../types"
import { useNotification } from "./notifications"
import { Button, Empty, Failure, Loading, Select, Textarea, statusNames, statusTransitions } from "./ui"

const eventTime = new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium", timeStyle: "short" })

export function TaskWorkflow({ task, onChanged, canManage }: { task: Task; onChanged: () => void; canManage: boolean }) {
  const [nextStatus, setNextStatus] = useState<Status | "">("")
  const [nextUser, setNextUser] = useState<string>("")
  const [note, setNote] = useState("")
  const [busy, setBusy] = useState<"status" | "assignee">()
  const [operationError, setOperationError] = useState<unknown>()
  const [pages, setPages] = useState<number[]>([])
  const notify = useNotification()
  const before = pages.at(-1)
  const members = useRemote(useCallback(signal => userOptions(signal, task.project_id), [task.project_id]))
  const events = useRemote(useCallback(signal => tasksApi.history(task.task_id, before, signal), [task.task_id, before]))
  const nextStatuses = statusTransitions[task.status_code] ?? []
  const canUnassign = task.assignee_id !== null && task.status_code === "new"
  const choices = members.data?.filter(user => user.user_id !== task.assignee_id) ?? []

  async function run(event: FormEvent, operation: "status" | "assignee") {
    event.preventDefault()
    if (busy || (operation === "status" ? !nextStatus : !nextUser)) return
    setBusy(operation)
    setOperationError(undefined)
    try {
      if (operation === "status" && nextStatus) {
        await tasksApi.transition(task.task_id, { expected_status: task.status_code, status_code: nextStatus, note: note.trim() || undefined })
        notify("Статус изменён.")
      } else {
        await tasksApi.reassign(task.task_id, { expected_assignee_id: task.assignee_id, assignee_id: nextUser === "none" ? null : Number(nextUser), note: note.trim() || undefined })
        notify("Назначение исполнителя обновлено.")
      }
      onChanged()
    } catch (error) {
      setOperationError(error)
      notify(errorMessage(error), "error")
    } finally { setBusy(undefined) }
  }

  return <>
    <section className="panel">
      <div className="panel-heading"><h2>Действия с задачей</h2></div>
      <div className="detail-body workflow">
        <p className="muted">Исполнитель: {userLabel(task.assignee_id?.toString() ?? null, members.data)}</p>
        {members.error !== undefined && <Failure error={members.error} onRetry={members.reload} />}
        {operationError !== undefined && <Failure error={operationError}
          onRetry={operationError instanceof ApiError && operationError.status === 409 ? onChanged : undefined} />}
        <Textarea label="Комментарий к изменению" rows={2} maxLength={500} value={note} onChange={event => setNote(event.target.value)} />
        <div className="workflow-actions">
          <form onSubmit={event => void run(event, "status")}>
            <Select label="Новый статус" value={nextStatus} disabled={!nextStatuses.length || Boolean(busy)}
              onChange={event => setNextStatus(event.target.value as Status | "")}>
              <option value="">{nextStatuses.length ? "Выберите статус" : "Конечный статус"}</option>
              {nextStatuses.map(status => <option value={status} key={status}>{statusNames[status]}</option>)}
            </Select>
            <Button type="submit" disabled={!nextStatus || Boolean(busy)}>{busy === "status" ? "Сохранение…" : "Сменить статус"}</Button>
          </form>
          {canManage && <form onSubmit={event => void run(event, "assignee")}>
            <Select label="Новый исполнитель" value={nextUser}
              disabled={members.loading || (!choices.length && !canUnassign) || Boolean(busy)}
              onChange={event => setNextUser(event.target.value)}>
              <option value="">Выберите исполнителя</option>
              {canUnassign && <option value="none">Снять назначение</option>}
              {choices.map(user => <option key={user.user_id} value={user.user_id}>{user.full_name}</option>)}
            </Select>
            <Button type="submit" disabled={!nextUser || Boolean(busy)}>{busy === "assignee" ? "Сохранение…" : "Изменить назначение"}</Button>
          </form>}
        </div>
      </div>
    </section>
    <section className="panel">
      <div className="panel-heading"><h2>История изменений</h2></div>
      {events.loading && <Loading />}
      {events.error !== undefined && <Failure error={events.error} onRetry={events.reload} />}
      {events.data && <>
        {events.data.length > 0 ? events.data.map(item => {
          const value = item.kind === "status" ? statusLabel : (raw: string | null) => userLabel(raw, members.data)
          return <article className="comment" key={item.event_id}>
            <div><time dateTime={item.created_at}>{eventTime.format(new Date(item.created_at))}</time> · {item.kind === "status" ? "Статус" : "Исполнитель"}</div>
            <p>{value(item.old_value)} → {value(item.new_value)}</p>
            {item.note && <p className="muted">{item.note}</p>}
          </article>
        }) : <Empty title="На этой странице пока нет изменений" />}
        {(Boolean(pages.length) || events.data.length === 20) && <div className="workflow-pages">
          <Button variant="secondary" disabled={!pages.length} onClick={() => setPages(value => value.slice(0, -1))}>Новые записи</Button>
          <Button variant="secondary" disabled={events.data.length < 20}
            onClick={() => { const last = events.data?.at(-1); if (last) setPages(value => [...value, last.event_id]) }}>Старые записи</Button>
        </div>}
      </>}
    </section>
  </>
}

function statusLabel(value: string | null) { return value ? statusNames[value as Status] ?? value : "—" }
function userLabel(value: string | null, users?: UserOption[]) {
  return value ? users?.find(user => String(user.user_id) === value)?.full_name ?? `Пользователь #${value}` : "Не назначен"
}
