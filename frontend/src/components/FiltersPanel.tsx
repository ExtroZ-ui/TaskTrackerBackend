import type { FormEvent, ReactNode } from "react"
import { Search, X } from "lucide-react"
import { Button, Input } from "./ui"

export type FilterValues = Record<string, string>
export type FilterErrors = Partial<Record<string, string>>
type Chip = { key: string; caption: string }

export function FiltersPanel({ values, errors, fromLabel, toLabel, fields, onChange, onApply, onReset, chips, onRemove }: {
  values: FilterValues; errors: FilterErrors; fromLabel: string; toLabel: string; fields: ReactNode
  onChange: (key: string, value: string) => void; onApply: (event: FormEvent) => void; onReset: () => void
  chips: Chip[]; onRemove: (key: string) => void
}) {
  return <div className="filter-panel">
    <form className="filters" onSubmit={onApply} noValidate>
      <div className="filter-primary">
        <Input label="Поиск" type="search" placeholder="Введите текст" maxLength={100} value={values.search}
          error={errors.search} onChange={event => onChange("search", event.target.value)} />
        {fields}
      </div>
      <div className="filter-ranges">
        <Input label={fromLabel} type="date" value={values.from} onChange={event => onChange("from", event.target.value)} />
        <Input label={toLabel} type="date" value={values.to} error={errors.to} onChange={event => onChange("to", event.target.value)} />
        <Input label="ID от" type="number" min={1} step={1} value={values.id_min} error={errors.id_min}
          onChange={event => onChange("id_min", event.target.value)} />
        <Input label="ID до" type="number" min={1} step={1} value={values.id_max} error={errors.id_max}
          onChange={event => onChange("id_max", event.target.value)} />
        <div className="filter-buttons"><Button type="submit"><Search size={15} aria-hidden /> Найти</Button>
          <Button variant="secondary" onClick={onReset}>Сбросить фильтры</Button></div>
      </div>
    </form>
    {chips.length > 0 && <div className="filter-chips" aria-label="Активные фильтры">
      {chips.map(chip => <button key={chip.key} type="button" onClick={() => onRemove(chip.key)} aria-label={`Убрать фильтр: ${chip.caption}`}>
        <span>{chip.caption}</span><X size={14} aria-hidden />
      </button>)}
    </div>}
  </div>
}
