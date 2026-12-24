import { ChartNoAxesColumn, ExternalLink, FolderKanban, LayoutDashboard, ListChecks, MessageSquare, PanelsTopLeft } from "lucide-react"
import { Link, NavLink, Outlet, useLocation } from "react-router-dom"

import { useAuth } from "../auth"
import { Button } from "./ui"

const navigation = [
  { to: "/", label: "Обзор", Icon: LayoutDashboard },
  { to: "/projects", label: "Проекты", Icon: FolderKanban },
  { to: "/tasks", label: "Задачи", Icon: ListChecks },
  { to: "/comments", label: "Комментарии", Icon: MessageSquare },
  { to: "/reports", label: "Отчёты", Icon: ChartNoAxesColumn },
]

export function Layout() {
  const { user, logout } = useAuth()
  const { pathname } = useLocation()
  const section = navigation.find(item => item.to === pathname || (item.to !== "/" && pathname.startsWith(item.to + "/")))
  return <div className="shell">
    <aside className="sidebar">
      <Link to="/" className="brand"><span><PanelsTopLeft size={20} aria-hidden /></span>Task Tracker</Link>
      <nav aria-label="Основная навигация">
        {navigation.filter(item => item.to !== "/reports" || user?.role !== "user").map(({ to, label, Icon }) =>
          <NavLink key={to} to={to} end={to === "/"}><Icon size={18} aria-hidden />{label}</NavLink>)}
      </nav>
    </aside>
    <div className="workspace">
      <header className="topbar"><span>{section?.label ?? "Страница не найдена"}</span>
        <div className="account-controls"><span>{user?.full_name}</span>
          <Button variant="secondary" onClick={logout}>Выйти</Button>
        </div>
      </header>
      <main className="content"><Outlet /></main>
      <footer className="footer">
        <span>Task Tracker</span>
        <a href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer">Документация API <ExternalLink size={13} aria-hidden /></a>
      </footer>
    </div>
  </div>
}
