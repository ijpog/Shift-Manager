import { Routes, Route, NavLink } from 'react-router-dom'
import Employees from './pages/Employees'
import Schedule from './pages/Schedule'
import Report from './pages/Report'

function App() {
  return (
    <div className="app">
      <nav className="sidebar">
        <h2>📅 Shift Manager</h2>
        <ul>
          <li><NavLink to="/" className={({ isActive }) => isActive ? 'active' : ''}>Сотрудники</NavLink></li>
          <li><NavLink to="/schedule" className={({ isActive }) => isActive ? 'active' : ''}>Расписание</NavLink></li>
          <li><NavLink to="/report" className={({ isActive }) => isActive ? 'active' : ''}>Отчёт</NavLink></li>
        </ul>
      </nav>
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Employees />} />
          <Route path="/schedule" element={<Schedule />} />
          <Route path="/report" element={<Report />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
