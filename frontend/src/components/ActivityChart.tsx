import {
  CategoryScale, Chart as ChartJS, Legend, LinearScale, LineElement, PointElement, Tooltip,
} from "chart.js"
import type { ChartData, ChartOptions } from "chart.js"
import { Line } from "react-chartjs-2"
import type { Trend } from "../api/reports"
import { Table } from "./ui"

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend)

const options: ChartOptions<"line"> = {
  responsive: true, maintainAspectRatio: false, animation: false,
  interaction: { intersect: false, mode: "index" },
  scales: {
    x: { grid: { display: false }, ticks: { maxTicksLimit: 10, maxRotation: 0, color: "#595959" } },
    y: { beginAtZero: true, ticks: { precision: 0, maxTicksLimit: 6, color: "#595959" }, grid: { color: "#e7e7e4" } },
  },
  plugins: { legend: { position: "bottom", labels: { color: "#333333", usePointStyle: true, padding: 18 } } },
}

export function ActivityChart({ trend }: { trend: Trend }) {
  const format = new Intl.DateTimeFormat("ru-RU", trend.granularity === "month"
    ? { month: "short", year: "2-digit", timeZone: "UTC" }
    : { day: "numeric", month: "short", timeZone: "UTC" })
  const rows = trend.points.map((point, index) => ({ ...point, index, label: format.format(new Date(point.bucket)) }))
  const data: ChartData<"line"> = {
    labels: rows.map(point => point.label),
    datasets: [
      { label: "Создано", data: rows.map(point => point.created_tasks), borderColor: "#252525", backgroundColor: "#252525", pointRadius: 2, tension: .2 },
      { label: "Завершено", data: rows.map(point => point.completed_tasks), borderColor: "#70706e", backgroundColor: "#70706e", pointRadius: 2, borderDash: [6, 4], tension: .2 },
    ],
  }
  return <>
    <div className="report-chart"><Line data={data} options={options} aria-label="График создания и завершения задач" role="img" /></div>
    <details className="chart-data"><summary>Значения графика</summary>
      <Table label="Значения графика" keyOf={row => row.index} rows={rows} columns={[
        { key: "bucket", title: "Дата", render: row => row.label },
        { key: "created", title: "Создано", render: row => row.created_tasks },
        { key: "completed", title: "Завершено", render: row => row.completed_tasks },
      ]} />
    </details>
  </>
}
