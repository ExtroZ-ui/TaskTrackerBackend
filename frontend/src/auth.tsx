import { createContext, useCallback, useContext, useEffect, useState } from "react"
import type { ReactNode } from "react"
import { Navigate, Outlet, useLocation } from "react-router-dom"
import { ApiError, client, tokenStorageKey, unauthorizedEvent } from "./api/client"
import { Button, Failure, Loading } from "./components/ui"

type Role = "user" | "manager" | "admin"
type Profile = { user_id: number; full_name: string; email: string; role: Role; is_active: boolean }
type Auth = {
  user: Profile | null
  login(email: string, password: string): Promise<void>
  register(fullName: string, email: string, password: string): Promise<void>
  logout(): void
}

const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Profile | null>(null)
  const [loading, setLoading] = useState(() => Boolean(sessionStorage.getItem(tokenStorageKey)))
  const [error, setError] = useState<unknown>()
  const [attempt, setAttempt] = useState(0)

  const logout = useCallback(() => {
    sessionStorage.removeItem(tokenStorageKey)
    setUser(null)
    setError(undefined)
    setLoading(false)
  }, [])

  useEffect(() => {
    window.addEventListener(unauthorizedEvent, logout)
    return () => window.removeEventListener(unauthorizedEvent, logout)
  }, [logout])

  useEffect(() => {
    if (!sessionStorage.getItem(tokenStorageKey)) return
    const controller = new AbortController()
    client.get<Profile>("/auth/me", { signal: controller.signal }).then(({ data }) => {
      if (!controller.signal.aborted) setUser(data)
    }).catch((failure: unknown) => {
      if (!controller.signal.aborted && !(failure instanceof ApiError && failure.status === 401)) setError(failure)
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false)
    })
    return () => controller.abort()
  }, [attempt])

  async function login(email: string, password: string) {
    const form = new URLSearchParams({ username: email, password, grant_type: "password" })
    const { data } = await client.post<{ access_token: string }>("/auth/login", form)
    const profile = await client.get<Profile>("/auth/me", { headers: { Authorization: "Bearer " + data.access_token } })
    sessionStorage.setItem(tokenStorageKey, data.access_token)
    setUser(profile.data)
  }

  async function register(fullName: string, email: string, password: string) {
    await client.post("/auth/register", { full_name: fullName, email, password })
  }

  if (loading) return <main className="auth-page"><Loading /></main>
  if (error !== undefined) return <main className="auth-page"><div className="panel form-panel form-stack">
    <Failure error={error} onRetry={() => { setError(undefined); setLoading(true); setAttempt(value => value + 1) }} />
    <Button onClick={logout}>Выйти</Button>
  </div></main>

  return <AuthContext.Provider value={{ user, login, register, logout }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error("AuthProvider is required")
  return auth
}

export function ProtectedRoute({ managerOnly = false }: { managerOnly?: boolean }) {
  const { user } = useAuth()
  const { pathname, search } = useLocation()
  if (!user) return <Navigate to="/login" replace state={{ from: pathname + search }} />
  if (managerOnly && user.role === "user") return <Navigate to="/" replace />
  return <Outlet />
}
