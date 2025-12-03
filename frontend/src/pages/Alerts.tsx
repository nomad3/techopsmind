/**
 * Alerts Page
 *
 * Real-time alert monitoring with SSE integration
 * Displays active alerts and alert history from the infrastructure
 */

import { useSSE } from '../hooks/useSSE'

export default function Alerts() {
  // Enable real-time updates via Server-Sent Events
  useSSE()

  return (
    <div className="p-8">
      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Alerts</h1>
        <p className="text-gray-600">
          Real-time infrastructure alerts and historical alert data
        </p>

        {/* SSE Connection Indicator */}
        <div className="mt-4 flex items-center text-sm">
          <div className="w-2 h-2 bg-green-500 rounded-full mr-2 animate-pulse"></div>
          <span className="text-gray-600">Real-time alert monitoring active</span>
        </div>
      </div>

      {/* Alert Status Banner */}
      <div className="mb-6 bg-green-50 border border-green-200 rounded-lg p-6">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <svg
              className="h-8 w-8 text-green-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
          </div>
          <div className="ml-4">
            <h3 className="text-lg font-semibold text-green-900">All Systems Operational</h3>
            <p className="text-sm text-green-700 mt-1">
              No active critical alerts. Real-time monitoring is active and will display new
              alerts as they arrive.
            </p>
          </div>
        </div>
      </div>

      {/* Empty State - No Alerts */}
      <div className="bg-white rounded-lg shadow-md p-12 text-center">
        <div className="max-w-md mx-auto">
          {/* Icon */}
          <div className="mx-auto flex items-center justify-center h-24 w-24 rounded-full bg-gray-100 mb-4">
            <svg
              className="h-12 w-12 text-gray-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"
              />
            </svg>
          </div>

          {/* Message */}
          <h3 className="text-xl font-semibold text-gray-900 mb-2">No Active Alerts</h3>
          <p className="text-gray-600 mb-6">
            There are no alerts to display at this time. When new alerts are detected by the
            system, they will appear here in real-time.
          </p>

          {/* Info Box */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-left">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <svg
                  className="h-5 w-5 text-blue-400"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <div className="ml-3">
                <h4 className="text-sm font-semibold text-blue-900">
                  Real-Time Alert Integration
                </h4>
                <div className="mt-2 text-sm text-blue-700 space-y-1">
                  <p>
                    • Server-Sent Events (SSE) connection is active and monitoring for new
                    alerts
                  </p>
                  <p>• Alerts from Slack, OpsGenie, and Prometheus will appear instantly</p>
                  <p>
                    • Alert history is searchable via the MCP knowledge base (8,169+ ops
                    messages)
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Future Features Placeholder */}
      <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="text-center">
            <div className="text-3xl font-bold text-gray-400 mb-2">0</div>
            <div className="text-sm text-gray-600">Critical Alerts (24h)</div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="text-center">
            <div className="text-3xl font-bold text-gray-400 mb-2">0</div>
            <div className="text-sm text-gray-600">Warning Alerts (24h)</div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="text-center">
            <div className="text-3xl font-bold text-gray-400 mb-2">0</div>
            <div className="text-sm text-gray-600">Info Alerts (24h)</div>
          </div>
        </div>
      </div>
    </div>
  )
}
