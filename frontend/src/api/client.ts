import axios from "axios"
import type { ApiErrorBody } from "../types"

export class ApiError extends Error {
  constructor(message: string, readonly status?: number, readonly field?: string) {
    super(message)
    this.name = "ApiError"
  }
}

export const client = axios.create({ baseURL: "/api", timeout: 12_000 })

client.interceptors.response.use(undefined, async (error: unknown) => {
  if (axios.isCancel(error)) return Promise.reject(error)
  if (!axios.isAxiosError<ApiErrorBody>(error)) return Promise.reject(error)
  const status = error.response?.status
  let data: ApiErrorBody | Blob | undefined = error.response?.data
  if (data instanceof Blob && data.type.includes("json")) {
    try { data = JSON.parse(await data.text()) as ApiErrorBody }
    catch { data = undefined }
  }
  if (data instanceof Blob) data = undefined
  const detail = typeof data?.detail === "string" ? data.detail : undefined
  const message = detail || (status && status < 500 ? "Не удалось выполнить запрос." : "Сервер недоступен. Проверьте запуск FastAPI.")
  return Promise.reject(new ApiError(message, status, data?.field))
})

export function errorMessage(error: unknown) {
  return error instanceof ApiError ? error.message : "Не удалось выполнить запрос."
}
