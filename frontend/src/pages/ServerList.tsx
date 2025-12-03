import { useState } from 'react'
import { ServerTable } from '../components/ServerTable'

export default function ServerList() {
  const [searchQuery, setSearchQuery] = useState('')

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Server Inventory</h1>
        <p className="text-gray-600">
          Search across 1,545 servers in 6 datacenters (NY, LDN, TYO, SG, UAT, DR)
        </p>
      </div>

      {/* Search Input */}
      <div className="mb-6">
        <div className="relative">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search servers by hostname, region, type, or service..."
            className="w-full px-4 py-3 pl-10 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
          />
          <svg
            className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
        </div>
        {!searchQuery && (
          <p className="mt-2 text-sm text-gray-500">
            Enter a search term to query the server inventory
          </p>
        )}
      </div>

      {/* Server Table - Only queries when search term exists */}
      {searchQuery && <ServerTable query={searchQuery} />}

      {/* Empty state when no search */}
      {!searchQuery && (
        <div className="bg-white border border-gray-200 rounded-lg p-12 text-center">
          <svg
            className="mx-auto h-12 w-12 text-gray-400 mb-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01"
            />
          </svg>
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            Ready to search
          </h3>
          <p className="text-gray-600 mb-1">
            Start typing to search through the server inventory
          </p>
          <p className="text-sm text-gray-500">
            Try searching for: "database", "jboss", "ppfx", or any hostname
          </p>
        </div>
      )}
    </div>
  )
}
