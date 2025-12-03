# Components and Hooks Usage

This document provides examples of how to use the ToolRunner component and useSSE hook.

## ToolRunner Component

The `ToolRunner` component provides a dynamic form-based interface for executing MCP tools with custom parameters.

### Basic Usage

```typescript
import { ToolRunner } from './components/ToolRunner'

// Simple usage with default hostname parameter
function HealthCheckPage() {
  return (
    <ToolRunner
      toolName="check_server_health"
      toolParams={[
        {
          name: 'hostname',
          type: 'string',
          required: true,
          description: 'Server hostname to check'
        }
      ]}
    />
  )
}
```

### Advanced Usage with Multiple Parameters

```typescript
import { ToolRunner } from './components/ToolRunner'

// Tool with multiple parameter types
function PrometheusQueryPage() {
  return (
    <ToolRunner
      toolName="query_prometheus"
      toolParams={[
        {
          name: 'query',
          type: 'string',
          required: true,
          description: 'PromQL query string'
        },
        {
          name: 'region',
          type: 'string',
          required: true,
          description: 'Region (NY, LDN, TYO, SG, UAT)',
          defaultValue: 'NY'
        },
        {
          name: 'limit',
          type: 'number',
          required: false,
          description: 'Max number of results',
          defaultValue: 100
        }
      ]}
    />
  )
}
```

### With Boolean Parameters

```typescript
import { ToolRunner } from './components/ToolRunner'

function AlertAnalysisPage() {
  return (
    <ToolRunner
      toolName="analyze_alerts"
      toolParams={[
        {
          name: 'region',
          type: 'string',
          required: false,
          description: 'Filter by region'
        },
        {
          name: 'limit',
          type: 'number',
          required: false,
          defaultValue: 30
        },
        {
          name: 'include_noise',
          type: 'boolean',
          required: false,
          defaultValue: false,
          description: 'Include known noisy alerts'
        }
      ]}
    />
  )
}
```

## useSSE Hook

The `useSSE` hook connects to the backend Server-Sent Events stream and automatically updates React Query cache with real-time data.

### Basic Integration

Add the hook to your root App component or main dashboard:

```typescript
import { useSSE } from './hooks/useSSE'

function App() {
  // Connect to SSE stream - automatically updates React Query cache
  useSSE()

  return (
    <div>
      {/* Your app components */}
    </div>
  )
}
```

### Using with System Status

```typescript
import { useQuery } from '@tanstack/react-query'
import { useSSE } from './hooks/useSSE'
import { api } from '../lib/api'

function Dashboard() {
  // Connect to SSE for real-time updates
  useSSE()

  // Query will be automatically updated when SSE sends 'status' events
  const { data: status } = useQuery({
    queryKey: ['status'],
    queryFn: api.getStatus,
    refetchInterval: 30000, // Fallback polling every 30s
  })

  return (
    <div>
      <h2>System Status</h2>
      {status && (
        <div>
          <p>Status: {status.status}</p>
          <p>CPU: {status.cpu_percent}%</p>
          <p>Memory: {status.memory_mb} MB</p>
          <p>Uptime: {status.uptime_hours} hours</p>
        </div>
      )}
    </div>
  )
}
```

### Using with Alerts

```typescript
import { useQuery } from '@tanstack/react-query'
import { useSSE } from './hooks/useSSE'
import { api } from '../lib/api'

function AlertsPage() {
  // Connect to SSE for real-time updates
  useSSE()

  // Query will be invalidated (refetched) when SSE sends 'new_alert' events
  const { data: alerts } = useQuery({
    queryKey: ['alerts'],
    queryFn: () => api.analyzeAlerts(),
  })

  return (
    <div>
      <h2>Recent Alerts</h2>
      {/* Alert list will automatically refresh when new alerts arrive */}
    </div>
  )
}
```

## Complete Integration Example

Here's a complete example showing both components working together:

```typescript
// src/pages/ToolsPage.tsx
import { useState } from 'react'
import { useSSE } from '../hooks/useSSE'
import { ToolRunner } from '../components/ToolRunner'

export default function ToolsPage() {
  // Enable real-time updates
  useSSE()

  const [selectedTool, setSelectedTool] = useState('check_server_health')

  const toolConfigs = {
    check_server_health: [
      {
        name: 'hostname',
        type: 'string' as const,
        required: true,
        description: 'Server hostname (e.g., ppfxiapp1)'
      }
    ],
    query_prometheus: [
      {
        name: 'query',
        type: 'string' as const,
        required: true,
        description: 'PromQL query'
      },
      {
        name: 'region',
        type: 'string' as const,
        required: true,
        description: 'Region code'
      }
    ]
  }

  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold mb-6">MCP Tools</h1>

      {/* Tool Selector */}
      <div className="mb-6">
        <label className="block text-sm font-medium mb-2">Select Tool:</label>
        <select
          value={selectedTool}
          onChange={(e) => setSelectedTool(e.target.value)}
          className="px-4 py-2 border rounded-lg"
        >
          <option value="check_server_health">Check Server Health</option>
          <option value="query_prometheus">Query Prometheus</option>
        </select>
      </div>

      {/* Tool Runner */}
      <ToolRunner
        toolName={selectedTool}
        toolParams={toolConfigs[selectedTool as keyof typeof toolConfigs]}
      />
    </div>
  )
}
```

## Notes

- **ToolRunner**: Handles all form state, validation, and error display automatically
- **useSSE**: Runs in the background, no UI - just updates React Query cache
- Both components use TypeScript for type safety
- Error handling is built-in with user-friendly messages
- Loading states are displayed during async operations
