/**
 * Tool Runner Component
 *
 * Dynamic component for executing MCP tools with:
 * - Dynamic form generation based on tool parameters
 * - Real-time execution status with loading states
 * - Formatted JSON output display
 * - Comprehensive error handling
 * - Support for different parameter types (string, number, boolean)
 */

import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api'

interface ToolRunnerProps {
  toolName: string
  toolParams?: ToolParam[]
}

interface ToolParam {
  name: string
  type: 'string' | 'number' | 'boolean'
  required?: boolean
  description?: string
  defaultValue?: any
}

export function ToolRunner({ toolName, toolParams = [] }: ToolRunnerProps) {
  // Initialize form state based on tool parameters
  const [formData, setFormData] = useState<Record<string, any>>(() => {
    const initial: Record<string, any> = {}
    toolParams.forEach((param) => {
      initial[param.name] = param.defaultValue ?? ''
    })
    return initial
  })

  // Mutation for calling the tool
  const runTool = useMutation({
    mutationFn: (params: Record<string, any>) => api.callTool(toolName, params),
    onSuccess: (data) => {
      console.log(`[ToolRunner] ${toolName} executed successfully:`, data)
    },
    onError: (error) => {
      console.error(`[ToolRunner] ${toolName} failed:`, error)
    },
  })

  // Handle input changes
  const handleInputChange = (paramName: string, value: any, type: string) => {
    let processedValue = value

    // Type conversion
    if (type === 'number') {
      processedValue = value === '' ? '' : Number(value)
    } else if (type === 'boolean') {
      processedValue = value === 'true'
    }

    setFormData((prev) => ({
      ...prev,
      [paramName]: processedValue,
    }))
  }

  // Handle form submission
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    // Filter out empty values for optional parameters
    const cleanedParams = Object.entries(formData).reduce(
      (acc, [key, value]) => {
        if (value !== '' && value !== null && value !== undefined) {
          acc[key] = value
        }
        return acc
      },
      {} as Record<string, any>
    )

    runTool.mutate(cleanedParams)
  }

  // Render input based on parameter type
  const renderInput = (param: ToolParam) => {
    const value = formData[param.name] ?? ''

    switch (param.type) {
      case 'boolean':
        return (
          <select
            value={String(value)}
            onChange={(e) => handleInputChange(param.name, e.target.value, 'boolean')}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="true">True</option>
            <option value="false">False</option>
          </select>
        )

      case 'number':
        return (
          <input
            type="number"
            value={value}
            onChange={(e) => handleInputChange(param.name, e.target.value, 'number')}
            placeholder={param.description || `Enter ${param.name}`}
            required={param.required}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        )

      default: // string
        return (
          <input
            type="text"
            value={value}
            onChange={(e) => handleInputChange(param.name, e.target.value, 'string')}
            placeholder={param.description || `Enter ${param.name}`}
            required={param.required}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        )
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-md p-6">
      {/* Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          Run Tool: <span className="font-mono text-blue-600">{toolName}</span>
        </h2>
        <p className="text-sm text-gray-600">
          Execute this MCP tool with custom parameters
        </p>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Dynamic parameter inputs */}
        {toolParams.map((param) => (
          <div key={param.name} className="space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              {param.name}
              {param.required && <span className="text-red-500 ml-1">*</span>}
              {param.description && (
                <span className="text-gray-500 font-normal ml-2">
                  ({param.description})
                </span>
              )}
            </label>
            {renderInput(param)}
          </div>
        ))}

        {/* Submit button */}
        <button
          type="submit"
          disabled={runTool.isPending}
          className={`w-full py-3 px-4 rounded-lg font-semibold text-white transition-colors ${
            runTool.isPending
              ? 'bg-gray-400 cursor-not-allowed'
              : 'bg-blue-600 hover:bg-blue-700 active:bg-blue-800'
          }`}
        >
          {runTool.isPending ? (
            <span className="flex items-center justify-center">
              <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin mr-2"></div>
              Running...
            </span>
          ) : (
            'Run Tool'
          )}
        </button>
      </form>

      {/* Error Display */}
      {runTool.isError && (
        <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg">
          <h3 className="text-sm font-semibold text-red-800 mb-2">Error</h3>
          <p className="text-sm text-red-700">
            {runTool.error instanceof Error
              ? runTool.error.message
              : 'An unknown error occurred'}
          </p>
        </div>
      )}

      {/* Success Display - Formatted JSON */}
      {runTool.isSuccess && runTool.data && (
        <div className="mt-6">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">Result</h3>
          <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 overflow-x-auto">
            <pre className="text-sm text-gray-800 whitespace-pre-wrap break-words">
              {JSON.stringify(runTool.data, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  )
}
