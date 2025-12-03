/**
 * Server Table Component
 *
 * Displays search results for servers in a table format with:
 * - Hostname, Region, Type, and Status columns
 * - Loading states
 * - Empty state handling
 * - Responsive design with Tailwind CSS
 */

import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import type { SearchResponse } from '../lib/types'

interface ServerTableProps {
  query: string
}

export function ServerTable({ query }: ServerTableProps) {
  const { data, isLoading, isError, error } = useQuery<SearchResponse>({
    queryKey: ['servers', query],
    queryFn: () => api.searchServers(query),
    enabled: !!query,
  })

  // Loading state
  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="flex items-center space-x-2">
          <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
          <span className="text-gray-600">Loading servers...</span>
        </div>
      </div>
    )
  }

  // Error state
  if (isError) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-center">
        <p className="text-red-800">
          Failed to load servers: {error instanceof Error ? error.message : 'Unknown error'}
        </p>
      </div>
    )
  }

  // Empty state (no results)
  if (!data || data.results.length === 0) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-12 text-center">
        <p className="text-gray-600">No servers found matching "{query}"</p>
        <p className="text-sm text-gray-500 mt-2">Try a different search term</p>
      </div>
    )
  }

  // Table with results
  return (
    <div className="overflow-x-auto">
      <div className="mb-3 text-sm text-gray-600">
        Found {data.total} server{data.total !== 1 ? 's' : ''}
      </div>

      <table className="min-w-full bg-white border border-gray-200 rounded-lg overflow-hidden">
        <thead className="bg-gray-100 border-b border-gray-200">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
              Hostname
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
              Region
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
              Type
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
              Status
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200">
          {data.results.map((server) => (
            <tr
              key={server.hostname}
              className="hover:bg-gray-50 transition-colors"
            >
              <td className="px-6 py-4 whitespace-nowrap">
                <span className="font-mono text-sm text-gray-900">
                  {server.hostname}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <span className="text-sm text-gray-700">
                  {server.region}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <span className="text-sm text-gray-700">
                  {server.server_type}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <span
                  className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                    server.status.toLowerCase() === 'active'
                      ? 'bg-green-100 text-green-800'
                      : server.status.toLowerCase() === 'inactive'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-gray-100 text-gray-800'
                  }`}
                >
                  {server.status}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
