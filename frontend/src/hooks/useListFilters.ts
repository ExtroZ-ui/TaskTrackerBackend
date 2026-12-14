import { useCallback, useEffect, useMemo, useState } from "react"
import { useSearchParams } from "react-router-dom"
import type { FilterErrors, FilterValues } from "../components/FiltersPanel"
import type { SortOrder } from "../types"

export const commonFilters = ["search", "from", "to", "id_min", "id_max"] as const
const numeric = new Set(["id_min", "id_max", "project", "assignee", "member", "author", "task"])
const choices: Record<string, string[]> = {
  role: ["manager", "member"], status: ["new", "in_progress", "review", "done"],
}

export function positiveId(value: string) {
  const parsed = Number(value)
  return /^\d+$/.test(value) && Number.isSafeInteger(parsed) && parsed > 0 ? parsed : undefined
}

function isDate(value: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith("0000")) return false
  const time = new Date(value)
  return !Number.isNaN(time.getTime()) && time.toISOString().slice(0, 10) === value
}

function validate(values: FilterValues) {
  const errors: FilterErrors = {}
  const length = values.search.trim().length
  if (length === 1 || length > 100) errors.search = "Введите от 2 до 100 символов."
  for (const key of ["id_min", "id_max"] as const) {
    if (values[key] && !positiveId(values[key])) errors[key] = "Введите целое положительное число."
  }
  if (!errors.id_min && !errors.id_max && values.id_min && values.id_max && Number(values.id_min) > Number(values.id_max)) {
    errors.id_max = "Верхняя граница меньше нижней."
  }
  if (values.from && values.to && values.from > values.to) errors.to = "Конец диапазона должен быть не раньше начала."
  return errors
}

function read(query: URLSearchParams, keys: readonly string[]) {
  const result: FilterValues = {}
  for (const key of keys) {
    let value = query.get(key)?.trim() ?? ""
    if (numeric.has(key) && value && !positiveId(value)) value = ""
    if ((key === "from" || key === "to") && !isDate(value)) value = ""
    if (choices[key] && !choices[key].includes(value)) value = ""
    result[key] = value
  }
  for (const key of Object.keys(validate(result))) result[key] = ""
  return result
}

export function useListFilters<S extends string>(keys: readonly string[], initialSort: S, allowedSort: readonly S[]) {
  const [query, setQuery] = useSearchParams()
  const applied = useMemo(() => read(query, keys), [query, keys])
  const source = JSON.stringify(applied)
  const [pending, setPending] = useState<{ source: string; values: FilterValues }>()
  const draft = pending?.source === source ? pending.values : applied
  const errors = validate(draft)
  const page = positiveId(query.get("page") ?? "") ?? 1
  const requested = query.get("sort_by") as S | null
  const field = requested && allowedSort.includes(requested) ? requested : initialSort
  const order: SortOrder = query.get("sort_order") === "desc" ? "desc" : "asc"

  const commit = useCallback((values: FilterValues) => {
    const updated = new URLSearchParams(query)
    for (const key of keys) {
      const value = values[key]?.trim()
      if (value) updated.set(key, value)
      else updated.delete(key)
    }
    updated.delete("page")
    if (updated.toString() !== query.toString()) setQuery(updated)
  }, [keys, query, setQuery])

  const changed = keys.some(key => draft[key].trim() !== applied[key])
  const valid = Object.keys(errors).length === 0
  useEffect(() => {
    if (!changed || !valid) return
    const timer = window.setTimeout(() => { setPending(undefined); commit(draft) }, draft.search.trim() !== applied.search ? 500 : 0)
    return () => window.clearTimeout(timer)
  }, [changed, valid, draft, applied.search, commit])

  function change(key: string, value: string) {
    setPending({ source, values: { ...draft, [key]: value } })
  }
  function reset() {
    setPending(undefined)
    commit({})
  }
  function remove(key: string) {
    setPending(undefined)
    commit({ ...applied, [key]: "" })
  }
  function sort(next: S) {
    const updated = new URLSearchParams(query)
    updated.set("sort_by", next)
    updated.set("sort_order", field === next && order === "asc" ? "desc" : "asc")
    updated.delete("page")
    setQuery(updated)
  }
  function goToPage(next: number) {
    const updated = new URLSearchParams(query)
    if (next === 1) updated.delete("page")
    else updated.set("page", String(next))
    setQuery(updated)
  }
  return { applied, draft, errors, page, field, order, change, reset, remove, sort, goToPage,
    submit: () => { if (valid) { setPending(undefined); commit(draft) } } }
}
