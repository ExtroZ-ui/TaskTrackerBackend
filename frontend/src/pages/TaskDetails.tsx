import { useCallback, useState } from "react"
import { ArrowLeft, Pencil } from "lucide-react"
import { Link, useParams } from "react-router-dom"
import { projectsApi } from "../api/projects"
import { tasksApi } from "../api/tasks"
import { ActionLink, dateLabel, Empty, Failure, Loading, Pagination, StatusTag } from "../components/ui"
import { useAuth } from "../auth"
import { TaskWorkflow } from "../components/TaskWorkflow"
import { TaskPdfDownload } from "../components/TaskPdfDownload"
import { useRemote } from "../hooks/useRemote"
import { recordId } from "./Forms"
import { NotFound } from "./Home"

export function TaskDetails() {
  const id = recordId(useParams().id)
  return id ? <Details key={id} id={id} /> : <NotFound />
}

function Details({ id }: { id: number }) {
  const { user } = useAuth()
  const canManage = user?.role !== "user"
  const [page, setPage] = useState(1)
  const result = useRemote(useCallback(async signal => {
    const task = await tasksApi.getById(id, signal)
    const project = await projectsApi.getById(task.project_id, signal)
    return { task, project }
  }, [id]))
  const comments = useRemote(useCallback(signal => tasksApi.comments(id, page, signal), [id, page]))
  const data = result.data
  return <>
    <Link className="text-link back-link" to="/tasks"><ArrowLeft size={15} aria-hidden /> К задачам</Link>
    {result.loading && <Loading />}
    {result.error !== undefined && <Failure error={result.error} onRetry={result.reload} />}
    {data && <>
      <div className="page-heading">
        <div><h1>{data.task.title}</h1><p>{data.project.name}</p></div>
        <div className="report-actions"><TaskPdfDownload id={id} />
          {canManage && <ActionLink to={`/tasks/${id}/edit`}><Pencil size={15} aria-hidden /> Редактировать</ActionLink>}</div>
      </div>
      <section className="panel">
        <div className="panel-heading"><h2>Карточка задачи</h2></div>
        <div className="detail-body">
          <dl className="detail-grid">
            <div><dt>Статус</dt><dd><StatusTag status={data.task.status_code} /></dd></div>
            <div><dt>Срок</dt><dd>{dateLabel(data.task.due_on)}</dd></div>
            <div><dt>Создана</dt><dd>{dateLabel(data.task.created_at)}</dd></div>
          </dl>
          <p>{data.task.description || "Описание отсутствует."}</p>
        </div>
      </section>
      <TaskWorkflow canManage={canManage} task={data.task} onChanged={result.reload} />
      <section className="panel">
        <div className="panel-heading"><h2>Комментарии</h2></div>
        {comments.loading && <Loading />}
        {comments.error !== undefined && <Failure error={comments.error} onRetry={comments.reload} />}
        {comments.data && (comments.data.items.length ?
          <>{comments.data.items.map(comment => <article className="comment" key={comment.comment_id}>
            <div>Пользователь #{comment.author_id} · {dateLabel(comment.created_at)}</div><p>{comment.body}</p>
          </article>)}<Pagination data={comments.data} onPage={setPage} /></> : <Empty title="Комментариев пока нет" />)}
      </section>
    </>}
  </>
}
