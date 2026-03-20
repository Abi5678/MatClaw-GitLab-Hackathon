import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Topbar from './components/Topbar'
import ControlPlane from './pages/ControlPlane'
import MemoryExplorer from './pages/MemoryExplorer'
import Landing from './pages/Landing'

function AppShell() {
  return (
    <div className="flex h-screen w-screen overflow-hidden mesh-bg">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Topbar />
        <main className="flex-1 overflow-y-auto p-4">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/app" element={<AppShell />}>
          <Route index element={<Navigate to="/app/control" replace />} />
          <Route path="control" element={<ControlPlane />} />
          <Route path="memory" element={<MemoryExplorer />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
