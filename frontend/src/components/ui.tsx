import { useEffect, useId, useRef } from "react"
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react"
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight, CircleAlert, LoaderCircle } from "lucide-react"
import { Link } from "react-router-dom"
import { errorMessage } from "../api/client"
import type { Page, SortOrder, Status } from "../types"
import styles from "./ui.module.css"

export const statusNames: Record<Status, string> = {
  new: "Новая", in_progress: "В работе", review: "На проверке", done: "Завершена",
}
export const statusTransitions: Record<Status, Status[]> = {
  new: ["in_progress"], in_progress: ["review"], review: ["done", "in_progress"], done: [],
}

export function dateLabel(value: string) {
  return new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(value)).replace(/ г\.$/, "")
}

type Variant = "primary" | "secondary" | "danger"
export function Button({ variant = "primary", className = "", type = "button", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button type={type} className={`${styles.button} ${styles[variant]} ${className}`} {...props} />
}

export function ActionLink({ to, children, variant = "primary" }: { to: string; children: ReactNode; variant?: Variant }) {
  return <Link to={to} className={`${styles.button} ${styles[variant]}`}>{children}</Link>
}

type FieldProps = { label: string; error?: string; hint?: string }
type FieldControl = { id: string; "aria-invalid"?: true; "aria-describedby"?: string }
function Field({ label, error, hint, children }: FieldProps & { children: (props: FieldControl) => ReactNode }) {
  const id = useId()
  return <div className={styles.field}>
    <label htmlFor={id}>{label}</label>
    {children({ id, "aria-invalid": error ? true : undefined, "aria-describedby": error || hint ? id + "-hint" : undefined })}
    {error ? <span id={id + "-hint"} className={styles.fieldError}>{error}</span> : hint && <span id={id + "-hint"} className={styles.hint}>{hint}</span>}
  </div>
}

export function Input({ label, error, hint, ...rest }: FieldProps & InputHTMLAttributes<HTMLInputElement>) {
  return <Field label={label} error={error} hint={hint}>{props => <input {...rest} {...props} />}</Field>
}
export function Select({ label, error, hint, children, ...rest }: FieldProps & SelectHTMLAttributes<HTMLSelectElement>) {
  return <Field label={label} error={error} hint={hint}>{props => <select {...rest} {...props}>{children}</select>}</Field>
}
export function Textarea({ label, error, hint, ...rest }: FieldProps & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <Field label={label} error={error} hint={hint}>{props => <textarea {...rest} {...props} />}</Field>
}

export function StatusTag({ status }: { status: Status }) {
  return <span className={`${styles.status} ${styles[status]}`}>{statusNames[status] || status}</span>
}

export interface Column<T, S extends string = string> {
  key: string
  title: string
  sort?: S
  render: (row: T) => ReactNode
}

export function Table<T, S extends string>({ columns, rows, keyOf, label, sort, onSort }: {
  columns: Column<T, S>[]; rows: T[]; keyOf: (row: T) => number | string; label: string
  sort?: { field: S; order: SortOrder }; onSort?: (field: S) => void
}) {
  return <div className={styles.tableScroll}>
    <table aria-label={label} className={styles.table}>
      <thead><tr>{columns.map(column => {
        const field = column.sort
        const active = field && sort?.field === field
        const Indicator = active ? (sort.order === "asc" ? ArrowUp : ArrowDown) : ArrowUpDown
        return <th key={column.key} scope="col" aria-sort={active ? (sort.order === "asc" ? "ascending" : "descending") : undefined}>
          {field && onSort ? <button className={styles.sort} onClick={() => onSort(field)}>{column.title} <Indicator size={13} aria-hidden /></button> : column.title}
        </th>
      })}</tr></thead>
      <tbody>{rows.map(row => <tr key={keyOf(row)}>{columns.map(column => <td key={column.key}>{column.render(row)}</td>)}</tr>)}</tbody>
    </table>
  </div>
}

export function Pagination({ data, onPage }: { data: Page<unknown>; onPage: (page: number) => void }) {
  const start = data.items.length ? (data.page - 1) * data.per_page + 1 : 0
  return <div className={styles.pagination}>
    <span role="status">{start ? `${start}–${start + data.items.length - 1} из ${data.total}` : `Всего: ${data.total}`}</span>
    <div>
      <Button variant="secondary" aria-label="Предыдущая страница" disabled={data.page <= 1} onClick={() => onPage(data.page - 1)}><ChevronLeft size={16} aria-hidden /></Button>
      <span>Страница {data.total_pages ? data.page : 0} из {data.total_pages}</span>
      <Button variant="secondary" aria-label="Следующая страница" disabled={data.page >= data.total_pages} onClick={() => onPage(data.page + 1)}><ChevronRight size={16} aria-hidden /></Button>
    </div>
  </div>
}

export function Loading() { return <div className={styles.feedback} role="status"><LoaderCircle className={styles.spin} size={19} aria-hidden /> Загрузка…</div> }
export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className={styles.empty}><strong>{title}</strong>{children && <div>{children}</div>}</div>
}
export function Failure({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  return <div className={styles.failure} role="alert">
    <CircleAlert size={18} aria-hidden /> <span>{errorMessage(error)}</span>
    {onRetry && <Button variant="secondary" onClick={onRetry}>Повторить</Button>}
  </div>
}

export function Confirm({ title, description, busy, onCancel, onConfirm }: {
  title: string; description: string; busy: boolean; onCancel: () => void; onConfirm: () => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const descriptionId = useId()
  useEffect(() => {
    const node = dialog.current
    node?.showModal()
    return () => node?.close()
  }, [])
  return <dialog ref={dialog} className={styles.dialog} aria-labelledby={titleId} aria-describedby={descriptionId}
    onCancel={event => { event.preventDefault(); if (!busy) onCancel() }}>
    <h2 id={titleId}>{title}</h2><p id={descriptionId}>{description}</p>
    <div><Button variant="secondary" onClick={onCancel} disabled={busy} autoFocus>Отмена</Button>
      <Button variant="danger" onClick={onConfirm} disabled={busy}>{busy ? "Удаление…" : "Удалить"}</Button></div>
  </dialog>
}
