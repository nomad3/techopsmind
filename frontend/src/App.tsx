import { Routes, Route, Link } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import ServerList from './pages/ServerList'
import Alerts from './pages/Alerts'
import { CommandPalette } from './components/CommandPalette'
import './App.css'

function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Global Command Palette (Cmd+K) */}
      <CommandPalette />
      {/* Navigation */}
      <nav className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex">
              <div className="flex-shrink-0 flex items-center">
                <h1 className="text-xl font-bold text-gray-900">Integral SRE</h1>
              </div>
              <div className="ml-6 flex space-x-8">
                <Link
                  to="/"
                  className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-900 hover:text-blue-600"
                >
                  Dashboard
                </Link>
                <Link
                  to="/servers"
                  className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-500 hover:text-gray-900"
                >
                  Servers
                </Link>
                <Link
                  to="/alerts"
                  className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-500 hover:text-gray-900"
                >
                  Alerts
                </Link>
              </div>
            </div>
          </div>
        </div>
      </nav>

      {/* Routes */}
      <main>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/servers" element={<ServerList />} />
          <Route path="/alerts" element={<Alerts />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
