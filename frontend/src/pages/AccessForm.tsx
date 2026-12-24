import { useState } from "react"
import type { FormEvent } from "react"
import { PanelsTopLeft } from "lucide-react"
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom"
import { errorMessage } from "../api/client"
import { useAuth } from "../auth"
import { Button, Input } from "../components/ui"

export function AccessForm({ registration = false }: { registration?: boolean }) {
  const { user, login, register } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)
  const state = location.state as { from?: string; registered?: boolean } | null
  const destination = state?.from && /^\/(?![/\\])/.test(state.from) ? state.from : "/"

  if (user) return <Navigate to={destination} replace />

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError("")
    try {
      if (registration) {
        await register(name, email, password)
        navigate("/login", { replace: true, state: { from: destination, registered: true } })
      } else {
        await login(email, password)
        navigate(destination, { replace: true })
      }
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }

  return <main className="auth-page">
    <div className="auth-card">
      <div className="brand"><span><PanelsTopLeft size={20} aria-hidden /></span>Task Tracker</div>
      <form className="panel form-panel form-stack" onSubmit={submit} aria-busy={busy}>
        <h1>{registration ? "Регистрация" : "Вход"}</h1>
        {state?.registered && <p role="status">Аккаунт создан. Войдите с указанными email и паролем.</p>}
        {error && <p role="alert" className="auth-error">{error}</p>}
        {registration && <Input label="Имя" required autoComplete="name" maxLength={120} value={name}
          onChange={event => setName(event.target.value)} />}
        <Input label="Email" type="email" required autoComplete="username" maxLength={254} value={email}
          onChange={event => setEmail(event.target.value)} />
        <Input label="Пароль" type="password" required minLength={registration ? 12 : undefined}
          autoComplete={registration ? "new-password" : "current-password"} value={password}
          hint={registration ? "Минимум 12 символов, до 72 байт UTF-8." : undefined}
          onChange={event => setPassword(event.target.value)} />
        <Button type="submit" disabled={busy}>{registration ? "Зарегистрироваться" : "Войти"}</Button>
        <Link className="text-link" state={{ from: destination }} to={registration ? "/login" : "/register"}>
          {registration ? "Уже есть аккаунт" : "Создать аккаунт"}
        </Link>
      </form>
    </div>
  </main>
}
