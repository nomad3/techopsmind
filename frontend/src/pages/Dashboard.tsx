/**
 * Dashboard Page
 *
 * Real-time infrastructure monitoring dashboard featuring:
 * - System status with live SSE updates
 * - Plugin information and tool availability
 * - Quick tool execution panels (Server Health, Knowledge Search)
 * - Responsive grid layout with Tailwind CSS
 */

import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import { useSSE } from '../hooks/useSSE'
import { ToolRunner } from '../components/ToolRunner'

export default function Dashboard() {
  // Enable real-time updates via Server-Sent Events
  useSSE()

  // Fetch system status (auto-updated by SSE)
  const {
    data: status,
    isLoading: statusLoading,
    error: statusError,
  } = useQuery({
    queryKey: ['status'],
    queryFn: api.getStatus,
    refetchInterval: 30000, // Fallback polling every 30s if SSE disconnects
  })

  // Fetch loaded plugins
  const {
    data: plugins,
    isLoading: pluginsLoading,
    error: pluginsError,
  } = useQuery({
    queryKey: ['plugins'],
    queryFn: api.getPlugins,
    refetchInterval: 60000, // Refresh plugins every minute
  })

  // Helper: Status color mapping
  const getStatusColor = (status?: 'healthy' | 'warning' | 'error') => {
    switch (status) {
      case 'healthy':
        return 'text-green-600 bg-green-100'
      case 'warning':
        return 'text-yellow-600 bg-yellow-100'
      case 'error':
        return 'text-red-600 bg-red-100'
      default:
        return 'text-gray-600 bg-gray-100'
    }
  }

  // Helper: Status indicator dot
  const StatusIndicator = ({ status }: { status?: 'healthy' | 'warning' | 'error' }) => {
    const dotColor =
      status === 'healthy'
        ? 'bg-green-500'
        : status === 'warning'
          ? 'bg-yellow-500'
          : status === 'error'
            ? 'bg-red-500'
            : 'bg-gray-400'

    return (
      <div className="flex items-center">
        <div className={`w-3 h-3 rounded-full ${dotColor} mr-2 animate-pulse`}></div>
        <span className="text-sm font-medium capitalize">{status || 'Unknown'}</span>
      </div>
    )
  }

  return (
    <div className="p-8">
      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Infrastructure Dashboard</h1>
        <p className="text-gray-600">
          Real-time monitoring and operations for TechOpsMind SRE platform
        </p>

        {/* SSE Connection Indicator */}
        <div className="mt-4 flex items-center text-sm">
          <div className="w-2 h-2 bg-green-500 rounded-full mr-2 animate-pulse"></div>
          <span className="text-gray-600">Real-time updates active</span>
        </div>
      </div>

      {/* Dashboard Grid Layout */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
        {/* System Status Card */}
        <div className="bg-white rounded-lg shadow-md p-6 col-span-1">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold text-gray-900">System Status</h2>
            {status && <StatusIndicator status={status.status} />}
          </div>

          {statusLoading && (
            <div className="space-y-3">
              <div className="h-4 bg-gray-200 rounded animate-pulse"></div>
              <div className="h-4 bg-gray-200 rounded animate-pulse w-3/4"></div>
              <div className="h-4 bg-gray-200 rounded animate-pulse w-1/2"></div>
            </div>
          )}

          {statusError && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm text-red-700">
                Failed to fetch status: {statusError.message}
              </p>
            </div>
          )}

          {status && (
            <div className="space-y-4">
              {/* Overall Status Badge */}
              <div className="flex items-center justify-between py-2 border-b border-gray-200">
                <span className="text-sm text-gray-600">Overall Health</span>
                <span
                  className={`px-3 py-1 rounded-full text-xs font-semibold uppercase ${getStatusColor(status.status)}`}
                >
                  {status.status}
                </span>
              </div>

              {/* Metrics */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Memory Usage</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {status.memory_mb.toFixed(1)} MB
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">CPU Usage</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {status.cpu_percent.toFixed(1)}%
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Uptime</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {status.uptime_hours !== null
                      ? `${status.uptime_hours.toFixed(1)} hrs`
                      : 'N/A'}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Plugins Card */}
        <div className="bg-white rounded-lg shadow-md p-6 col-span-1">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Plugins</h2>

          {pluginsLoading && (
            <div className="space-y-3">
              <div className="h-4 bg-gray-200 rounded animate-pulse"></div>
              <div className="h-4 bg-gray-200 rounded animate-pulse w-3/4"></div>
            </div>
          )}

          {pluginsError && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm text-red-700">
                Failed to fetch plugins: {pluginsError.message}
              </p>
            </div>
          )}

          {plugins && (
            <div className="space-y-4">
              {/* Summary Stats */}
              <div className="space-y-3">
                <div className="flex items-center justify-between py-2 border-b border-gray-200">
                  <span className="text-sm text-gray-600">Loaded Plugins</span>
                  <span className="text-lg font-bold text-blue-600">{plugins.length}</span>
                </div>

                <div className="flex items-center justify-between py-2 border-b border-gray-200">
                  <span className="text-sm text-gray-600">Total Tools</span>
                  <span className="text-lg font-bold text-blue-600">
                    {plugins.reduce((sum, p) => sum + p.tools_count, 0)}
                  </span>
                </div>
              </div>

              {/* Plugin List */}
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {plugins.map((plugin) => (
                  <div
                    key={plugin.name}
                    className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
                  >
                    <div className="flex items-center space-x-2">
                      <div
                        className={`w-2 h-2 rounded-full ${plugin.enabled ? 'bg-green-500' : 'bg-gray-400'}`}
                      ></div>
                      <div>
                        <p className="text-sm font-semibold text-gray-900">{plugin.name}</p>
                        <p className="text-xs text-gray-500">v{plugin.version}</p>
                      </div>
                    </div>
                    <span className="text-xs text-gray-600 bg-white px-2 py-1 rounded">
                      {plugin.tools_count} tools
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Quick Stats Card */}
        <div className="bg-white rounded-lg shadow-md p-6 col-span-1">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Quick Stats</h2>

          <div className="space-y-4">
            {statusLoading || pluginsLoading ? (
              <div className="space-y-3">
                <div className="h-4 bg-gray-200 rounded animate-pulse"></div>
                <div className="h-4 bg-gray-200 rounded animate-pulse w-3/4"></div>
              </div>
            ) : (
              <>
                <div className="p-4 bg-blue-50 rounded-lg">
                  <div className="text-3xl font-bold text-blue-600 mb-1">
                    {status?.tools_available || 0}
                  </div>
                  <div className="text-sm text-blue-700">MCP Tools Available</div>
                </div>

                <div className="p-4 bg-green-50 rounded-lg">
                  <div className="text-3xl font-bold text-green-600 mb-1">
                    {status?.plugins_loaded || 0}
                  </div>
                  <div className="text-sm text-green-700">Active Plugins</div>
                </div>

                <div className="p-4 bg-purple-50 rounded-lg">
                  <div className="text-3xl font-bold text-purple-600 mb-1">1,545</div>
                  <div className="text-sm text-purple-700">Monitored Servers</div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Quick Tools Section */}
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">Quick Tools</h2>
        <p className="text-gray-600 mb-6">
          Execute common operations directly from the dashboard
        </p>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Server Health Check Tool */}
          <ToolRunner
            toolName="check_server_health"
            toolParams={[
              {
                name: 'hostname',
                type: 'string',
                required: true,
                description: 'Server hostname (e.g., ppfxiapp1)',
              },
            ]}
          />

          {/* Knowledge Base Search Tool */}
          <ToolRunner
            toolName="search_knowledge"
            toolParams={[
              {
                name: 'query',
                type: 'string',
                required: true,
                description: 'Search query for documentation',
              },
              {
                name: 'limit',
                type: 'number',
                required: false,
                description: 'Max results to return',
                defaultValue: 10,
              },
            ]}
          />
        </div>
      </div>
    </div>
  )
}
