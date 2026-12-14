import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { BrowserRouter, Route, Routes } from "react-router-dom"
import { Layout } from "./components/layout"
import { NotificationProvider } from "./components/notifications"
import { Home, NotFound } from "./pages/Home"
import { AnalyticsReport } from "./pages/AnalyticsReport"
import { Comments, Projects, Tasks } from "./pages/Lists"
import { ProjectForm, TaskForm } from "./pages/Forms"
import { TaskDetails } from "./pages/TaskDetails"
import "./style.css"

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <NotificationProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="projects" element={<Projects />} />
            <Route path="projects/new" element={<ProjectForm />} />
            <Route path="projects/:id/edit" element={<ProjectForm />} />
            <Route path="tasks" element={<Tasks />} />
            <Route path="tasks/new" element={<TaskForm />} />
            <Route path="tasks/:id" element={<TaskDetails />} />
            <Route path="tasks/:id/edit" element={<TaskForm />} />
            <Route path="reports" element={<AnalyticsReport />} />
            <Route path="comments" element={<Comments />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </NotificationProvider>
    </BrowserRouter>
  </StrictMode>,
)
