import { client } from "./client"
import type { MemberRole, UserOption } from "../types"

export async function userOptions(signal: AbortSignal, projectId?: number, role?: MemberRole) {
  const options: UserOption[] = []
  let after: number | undefined
  for (;;) {
    const { data } = await client.get<UserOption[]>("/users/options", { params: { project_id: projectId, role, after }, signal })
    options.push(...data)
    if (data.length < 100) return options
    after = data[data.length - 1].user_id
  }
}
