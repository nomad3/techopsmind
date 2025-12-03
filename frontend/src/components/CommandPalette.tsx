import { Command } from 'cmdk'
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'

export function CommandPalette() {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()

  // Cmd+K (Mac) / Ctrl+K (Windows) to toggle
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === 'k' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        setOpen((open) => !open)
      }
    }
    document.addEventListener('keydown', down)
    return () => document.removeEventListener('keydown', down)
  }, [])

  return (
    <Command.Dialog
      open={open}
      onOpenChange={setOpen}
      className="fixed inset-0 z-50"
    >
      {/* Dark overlay backdrop */}
      <div className="fixed inset-0 bg-black/50 backdrop-blur-sm" />

      {/* Command palette modal */}
      <div className="fixed left-1/2 top-1/2 w-full max-w-2xl -translate-x-1/2 -translate-y-1/2 rounded-lg border border-gray-700 bg-gray-900 shadow-2xl">
        <Command.Input
          placeholder="Search anything..."
          className="w-full border-b border-gray-700 bg-transparent px-4 py-3 text-base text-white placeholder-gray-400 outline-none"
        />
        <Command.List className="max-h-96 overflow-y-auto p-2">
          <Command.Empty className="px-4 py-8 text-center text-sm text-gray-400">
            No results found.
          </Command.Empty>

          <Command.Group
            heading="Search"
            className="mb-2"
          >
            <div className="px-2 py-1.5 text-xs font-semibold text-gray-400">
              Search
            </div>
            <Command.Item
              onSelect={() => {
                navigate('/servers')
                setOpen(false)
              }}
              className="flex cursor-pointer items-center gap-2 rounded-md px-4 py-2 text-sm text-gray-200 hover:bg-gray-800 data-[selected=true]:bg-gray-800"
            >
              Search servers...
            </Command.Item>
            <Command.Item
              onSelect={() => {
                navigate('/alerts')
                setOpen(false)
              }}
              className="flex cursor-pointer items-center gap-2 rounded-md px-4 py-2 text-sm text-gray-200 hover:bg-gray-800 data-[selected=true]:bg-gray-800"
            >
              Search alerts...
            </Command.Item>
          </Command.Group>

          <Command.Group
            heading="Tools"
            className="mb-2"
          >
            <div className="px-2 py-1.5 text-xs font-semibold text-gray-400">
              Tools
            </div>
            <Command.Item
              onSelect={() => {
                /* run tool */
                setOpen(false)
              }}
              className="flex cursor-pointer items-center gap-2 rounded-md px-4 py-2 text-sm text-gray-200 hover:bg-gray-800 data-[selected=true]:bg-gray-800"
            >
              Check server health...
            </Command.Item>
            <Command.Item
              onSelect={() => {
                /* analyze */
                setOpen(false)
              }}
              className="flex cursor-pointer items-center gap-2 rounded-md px-4 py-2 text-sm text-gray-200 hover:bg-gray-800 data-[selected=true]:bg-gray-800"
            >
              Analyze alerts...
            </Command.Item>
          </Command.Group>
        </Command.List>

        {/* Keyboard hint */}
        <div className="border-t border-gray-700 px-4 py-2 text-xs text-gray-400">
          <kbd className="rounded bg-gray-800 px-1.5 py-0.5">↑↓</kbd> to navigate,{' '}
          <kbd className="rounded bg-gray-800 px-1.5 py-0.5">Enter</kbd> to select,{' '}
          <kbd className="rounded bg-gray-800 px-1.5 py-0.5">Esc</kbd> to close
        </div>
      </div>
    </Command.Dialog>
  )
}
