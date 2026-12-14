import { client } from "./client"
import type { Page, Project, ProjectCreate, ProjectParams, ProjectWrite } from "../types"

export const projectsApi = {
  getAll: (params: ProjectParams, signal?: AbortSignal) =>
    client.get<Page<Project>>("/projects/", { params, signal }).then(({ data }) => data),
  getById: (id: number, signal?: AbortSignal) =>
    client.get<Project>(`/projects/${id}`, { signal }).then(({ data }) => data),
  create: (body: ProjectCreate) => client.post<Project>("/projects/", body).then(({ data }) => data),
  update: (id: number, body: ProjectWrite) => client.put<Project>(`/projects/${id}`, body).then(({ data }) => data),
  delete: (id: number) => client.delete<void>(`/projects/${id}`),
}

export async function projectOptions(signal: AbortSignal) {
  const options: Project[] = []
  for (let page = 1; ; page++) {
    const result = await projectsApi.getAll({ page, per_page: 100 }, signal)
    options.push(...result.items)
    if (page >= result.total_pages) return options
  }
}
