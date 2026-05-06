import { Routes, Route } from 'react-router-dom'
import { Layout } from 'antd'
import MainLayout from './components/Layout/MainLayout'
import MemberManagement from './pages/MemberManagement'
import ProjectCreate from './pages/ProjectCreate'
import ProjectList from './pages/ProjectList'
import TaskAllocation from './pages/TaskAllocation'
import Dashboard from './pages/Dashboard'
import PMDashboard from './pages/PMDashboard'
import MemberProfile from './pages/MemberProfile'

function App() {
  return (
    <Routes>
      <Route path="/" element={<MainLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="pm-dashboard" element={<PMDashboard />} />
        <Route path="members" element={<MemberManagement />} />
        <Route path="members/:memberId" element={<MemberProfile />} />
        <Route path="projects" element={<ProjectList />} />
        <Route path="projects/create" element={<ProjectCreate />} />
        <Route path="tasks" element={<TaskAllocation />} />
      </Route>
    </Routes>
  )
}

export default App
