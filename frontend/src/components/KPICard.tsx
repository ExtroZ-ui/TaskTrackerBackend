import type { LucideIcon } from "lucide-react"

const number = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 })

export function reportNumber(value: number | null) {
  return value == null ? "—" : number.format(value)
}

export function KPICard({ label, value, unit, Icon }: { label: string; value: number | null; unit?: string; Icon: LucideIcon }) {
  return <div className="metric">
    <div><span>{label}</span><Icon size={17} aria-hidden /></div>
    <strong>{reportNumber(value)} {value !== null && unit && <small>{unit}</small>}</strong>
  </div>
}
