import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react"
import type { ReactNode } from "react"
import { Check, CircleAlert, X } from "lucide-react"

type Notice = { id: number; message: string; type: "success" | "error" }
type Notify = (message: string, type?: Notice["type"]) => void
const NotificationContext = createContext<Notify | null>(null)

export function NotificationProvider({ children }: { children: ReactNode }) {
  const [notices, setNotices] = useState<Notice[]>([])
  const timers = useRef(new Map<number, number>())
  const nextId = useRef(0)
  const dismiss = useCallback((id: number) => {
    window.clearTimeout(timers.current.get(id))
    timers.current.delete(id)
    setNotices(items => items.filter(item => item.id !== id))
  }, [])
  const notify = useCallback<Notify>((message, type = "success") => {
    const id = ++nextId.current
    setNotices(items => [...items.slice(-2), { id, message, type }])
    timers.current.set(id, window.setTimeout(() => dismiss(id), type === "error" ? 8000 : 4500))
  }, [dismiss])
  useEffect(() => {
    const current = timers.current
    return () => { current.forEach(timer => window.clearTimeout(timer)); current.clear() }
  }, [])
  return <NotificationContext.Provider value={notify}>
    {children}
    <div className="notices">
      {notices.map(notice => <div key={notice.id} className="notice" role={notice.type === "error" ? "alert" : "status"}>
        {notice.type === "success" ? <Check size={18} aria-hidden /> : <CircleAlert size={18} aria-hidden />}
        <span>{notice.message}</span>
        <button aria-label="Закрыть уведомление" onClick={() => dismiss(notice.id)}><X size={16} aria-hidden /></button>
      </div>)}
    </div>
  </NotificationContext.Provider>
}

export function useNotification() {
  const notify = useContext(NotificationContext)
  if (!notify) throw new Error("NotificationProvider is required")
  return notify
}
