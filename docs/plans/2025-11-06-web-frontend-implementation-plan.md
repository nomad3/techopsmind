# TechOpsMind Web Frontend - Implementation Plan

**Date**: 2025-11-06
**Based On**: docs/plans/2025-11-06-techopsmind-web-frontend-design.md
**Timeline**: 5-6 weeks
**Team**: 1-2 developers

---

## Project Setup

### Prerequisites
- Node.js 18+ installed
- Python 3.10+ (already have)
- TechOpsMind working (✅ have this)
- Git branch: `refactor/company-agnostic`

### Initial Setup (Day 1, 2-3 hours)

**Task 1.1: Create project structure**
```bash
mkdir -p frontend backend
cd frontend
npm create vite@latest . -- --template react-ts
npm install
```

**Task 1.2: Install frontend dependencies**
```bash
# Core
npm install react-router-dom@latest
npm install @tanstack/react-query@latest
npm install zustand@latest

# UI
npm install tailwindcss@latest postcss autoprefixer
npm install class-variance-authority clsx tailwind-merge
npm install lucide-react  # Icons

# shadcn/ui (install via CLI)
npx shadcn-ui@latest init

# Command palette
npm install cmdk@latest

# Charts
npm install recharts@latest

# Tables
npm install @tanstack/react-table@latest

# SSE
npm install eventsource-parser@latest
```

**Task 1.3: Set up FastAPI backend**
```bash
cd ../backend
poetry init
poetry add fastapi uvicorn[standard] python-multipart
poetry add sse-starlette  # For SSE
poetry add pydantic-settings
```

**Task 1.4: Configure Tailwind**
```javascript
// frontend/tailwind.config.js
export default {
  darkMode: ["class"],
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        techops: {
          navy: "#0A0E27",
          cyan: "#00D9FF",
          purple: "#B84FFF",
        }
      }
    }
  }
}
```

**Verification**:
- Frontend runs: `npm run dev` → http://localhost:5173
- Backend runs: `uvicorn main:app --reload` → http://localhost:8000

---

## Phase 1: Foundation (Week 1)

### Backend Foundation (3-4 days)

**Task 1.5: Create FastAPI app structure**

File: `backend/main.py`
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="TechOpsMind API",
    version="1.0.0",
    description="Management API for TechOpsMind MCP Server"
)

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "TechOpsMind API v1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}
```

**Task 1.6: Import MCP server**

File: `backend/api/mcp_service.py`
```python
import sys
from pathlib import Path

# Add parent directory to path to import opsmind
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from opsmind import mcp_server
from opsmind.knowledge_base import KnowledgeBase
from core.plugins.loader import PluginLoader

class MCPService:
    """Wrapper for MCP server operations"""

    def __init__(self):
        self.kb = KnowledgeBase(persist_directory="opsmind/data/knowledge_base")
        self.plugin_loader = PluginLoader("plugins")
        self.plugins = {}

    async def load_plugins(self):
        """Load plugins on startup"""
        self.plugins = self.plugin_loader.load_all_plugins(["integral"])

    async def call_tool(self, tool_name: str, params: dict):
        """Call any MCP tool"""
        handler_name = f"handle_{tool_name}"
        handler = getattr(mcp_server, handler_name, None)

        if not handler:
            raise ValueError(f"Tool {tool_name} not found")

        result = await handler(params)
        return result[0].text if result else None

# Global instance
mcp_service = MCPService()
```

**Task 1.7: Create status endpoint**

File: `backend/api/routes/status.py`
```python
from fastapi import APIRouter
from ..mcp_service import mcp_service
from opsmind.resource_monitor import get_resource_monitor
import psutil

router = APIRouter(prefix="/api", tags=["status"])

@router.get("/status")
async def get_status():
    """Get system status"""
    monitor = get_resource_monitor()
    stats = monitor.get_stats()

    return {
        "status": "healthy" if stats["memory_mb"] < 2000 else "warning",
        "memory_mb": stats["memory_mb"],
        "cpu_percent": stats["cpu_percent"],
        "uptime_hours": None,  # TODO: track uptime
        "plugins_loaded": len(mcp_service.plugins),
        "tools_available": sum(
            len(p.get_tools()) for p in mcp_service.plugins.values()
        )
    }

@router.get("/plugins")
async def get_plugins():
    """List loaded plugins"""
    return [
        {
            "name": name,
            "version": plugin.metadata.get("version"),
            "tools_count": plugin.metadata.get("tools_count"),
            "enabled": True
        }
        for name, plugin in mcp_service.plugins.items()
    ]
```

**Task 1.8: Wire up backend startup**

File: `backend/main.py` (updated)
```python
from fastapi import FastAPI
from contextlib import asynccontextmanager
from api.routes import status
from api.mcp_service import mcp_service

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: load plugins
    await mcp_service.load_plugins()
    yield
    # Shutdown: cleanup
    mcp_service.plugin_loader.cleanup_all()

app = FastAPI(lifespan=lifespan)
app.include_router(status.router)
```

**Verification**:
- `curl http://localhost:8000/api/status` → Returns system status
- `curl http://localhost:8000/api/plugins` → Returns plugin list

---

### Frontend Foundation (3-4 days)

**Task 1.9: Set up React Query**

File: `frontend/src/main.tsx`
```typescript
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30000, // 30s
      refetchOnWindowFocus: false,
    },
  },
})

ReactDOM.createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={queryClient}>
    <App />
    <ReactQueryDevtools />
  </QueryClientProvider>
)
```

**Task 1.10: Create API client**

File: `frontend/src/lib/api-client.ts`
```typescript
const API_BASE = 'http://localhost:8000'

export const api = {
  // Status
  getStatus: async () => {
    const res = await fetch(`${API_BASE}/api/status`)
    return res.json()
  },

  getPlugins: async () => {
    const res = await fetch(`${API_BASE}/api/plugins`)
    return res.json()
  },

  // Search
  searchServers: async (query: string) => {
    const res = await fetch(`${API_BASE}/api/search/servers`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query })
    })
    return res.json()
  },

  // Tools
  callTool: async (toolName: string, params: any) => {
    const res = await fetch(`${API_BASE}/api/tools/${toolName}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params)
    })
    return res.json()
  }
}
```

**Task 1.11: Create basic dashboard**

File: `frontend/src/components/Dashboard.tsx`
```typescript
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api-client'

export function Dashboard() {
  const { data: status } = useQuery({
    queryKey: ['status'],
    queryFn: api.getStatus,
    refetchInterval: 30000 // Every 30s
  })

  const { data: plugins } = useQuery({
    queryKey: ['plugins'],
    queryFn: api.getPlugins
  })

  return (
    <div className="p-8">
      <h1 className="text-4xl font-bold mb-8">TechOpsMind</h1>

      <div className="grid grid-cols-3 gap-4">
        <Card>
          <h3>System Status</h3>
          <p className="text-2xl">
            {status?.status === 'healthy' ? '● Healthy' : '⚠ Warning'}
          </p>
          <p>Memory: {status?.memory_mb}MB</p>
        </Card>

        <Card>
          <h3>Plugins</h3>
          <p className="text-2xl">{plugins?.length || 0} loaded</p>
          <p>{status?.tools_available || 0} tools</p>
        </Card>

        <Card>
          <h3>Quick Actions</h3>
          <button>Search Servers</button>
          <button>View Alerts</button>
        </Card>
      </div>
    </div>
  )
}
```

**Verification**: Dashboard shows real data from backend

---

## Phase 2: Core Features (Week 2)

### Command Palette (2 days)

**Task 2.1: Install and configure cmdk**
```bash
npm install cmdk
```

**Task 2.2: Create command palette component**

File: `frontend/src/components/CommandPalette.tsx`
```typescript
import { Command } from 'cmdk'
import { useState, useEffect } from 'react'

export function CommandPalette() {
  const [open, setOpen] = useState(false)

  // Cmd+K to toggle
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
    <Command.Dialog open={open} onOpenChange={setOpen}>
      <Command.Input placeholder="Search anything..." />
      <Command.List>
        <Command.Empty>No results found.</Command.Empty>

        <Command.Group heading="Search">
          <Command.Item onSelect={() => {/* search servers */}}>
            Search servers...
          </Command.Item>
          <Command.Item onSelect={() => {/* search alerts */}}>
            Search alerts...
          </Command.Item>
        </Command.Group>

        <Command.Group heading="Tools">
          <Command.Item onSelect={() => {/* run tool */}}>
            Check server health...
          </Command.Item>
          <Command.Item onSelect={() => {/* analyze */}}>
            Analyze alerts...
          </Command.Item>
        </Command.Group>
      </Command.List>
    </Command.Dialog>
  )
}
```

**Verification**: Cmd+K opens palette, can navigate with keyboard

---

### Server Search (2 days)

**Task 2.3: Create search endpoint**

File: `backend/api/routes/search.py`
```python
from fastapi import APIRouter
from pydantic import BaseModel
from ..mcp_service import mcp_service

router = APIRouter(prefix="/api/search", tags=["search"])

class SearchRequest(BaseModel):
    query: str
    region: str | None = None
    limit: int = 100

@router.post("/servers")
async def search_servers(req: SearchRequest):
    """Search server inventory"""
    results = mcp_service.kb.search_inventory(
        req.query,
        region=req.region,
        n_results=req.limit
    )

    return {
        "status": "success",
        "results": results,
        "total": len(results)
    }
```

**Task 2.4: Create server table component**

File: `frontend/src/components/ServerTable.tsx`
```typescript
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'

export function ServerTable({ query }: { query: string }) {
  const { data, isLoading } = useQuery({
    queryKey: ['servers', query],
    queryFn: () => api.searchServers(query),
    enabled: !!query
  })

  if (isLoading) return <div>Loading...</div>

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Hostname</TableHead>
          <TableHead>Region</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Status</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {data?.results.map((server) => (
          <TableRow key={server.hostname}>
            <TableCell>{server.hostname}</TableCell>
            <TableCell>{server.region}</TableCell>
            <TableCell>{server.server_type}</TableCell>
            <TableCell>{server.status}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
```

**Verification**: Can search and see results in table

---

## Phase 3: All Tools + Real-Time (Week 3)

### Tool Endpoints (3 days)

**Task 3.1: Create tool router**

File: `backend/api/routes/tools.py`
```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..mcp_service import mcp_service

router = APIRouter(prefix="/api/tools", tags=["tools"])

class ToolRequest(BaseModel):
    params: dict

@router.post("/check-server-health")
async def check_server_health(hostname: str):
    try:
        result = await mcp_service.call_tool(
            "check_server_health",
            {"hostname": hostname}
        )
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze-alerts")
async def analyze_alerts(region: str | None = None, limit: int = 30):
    result = await mcp_service.call_tool(
        "analyze_alerts",
        {"region": region, "limit": limit}
    )
    return {"status": "success", "data": result}

# Add endpoints for all 33 tools...
@router.post("/query-prometheus")
async def query_prometheus(query: str, region: str):
    result = await mcp_service.call_tool(
        "query_prometheus",
        {"query": query, "region": region}
    )
    return {"status": "success", "data": result}

# ... (repeat for all tools)
```

**Task 3.2: Create tool runner UI**

File: `frontend/src/components/ToolRunner.tsx`
```typescript
import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

export function ToolRunner({ toolName }: { toolName: string }) {
  const [hostname, setHostname] = useState('')

  const runTool = useMutation({
    mutationFn: (params: any) => api.callTool(toolName, params),
  })

  return (
    <div className="p-6">
      <h2 className="text-2xl mb-4">Run Tool: {toolName}</h2>

      <div className="space-y-4">
        <Input
          placeholder="Hostname"
          value={hostname}
          onChange={(e) => setHostname(e.target.value)}
        />

        <Button
          onClick={() => runTool.mutate({ hostname })}
          disabled={runTool.isPending}
        >
          {runTool.isPending ? 'Running...' : 'Run Tool'}
        </Button>
      </div>

      {runTool.data && (
        <div className="mt-6 p-4 bg-gray-100 rounded">
          <pre>{JSON.stringify(runTool.data, null, 2)}</pre>
        </div>
      )}
    </div>
  )
}
```

**Verification**: Can run check_server_health from UI

---

### Real-Time Events (2 days)

**Task 3.3: Create SSE endpoint**

File: `backend/api/routes/events.py`
```python
from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse
import asyncio
import json

router = APIRouter(prefix="/api/events", tags=["events"])

@router.get("/stream")
async def event_stream():
    async def generate():
        while True:
            # System status every 10s
            status = get_system_status()
            yield {
                "event": "status",
                "data": json.dumps(status)
            }

            # Check for new alerts
            # (This would check slack_messages collection for recent additions)

            await asyncio.sleep(10)

    return EventSourceResponse(generate())
```

**Task 3.4: Create SSE hook**

File: `frontend/src/hooks/useSSE.ts`
```typescript
import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'

export function useSSE() {
  const queryClient = useQueryClient()

  useEffect(() => {
    const eventSource = new EventSource('http://localhost:8000/api/events/stream')

    eventSource.addEventListener('status', (e) => {
      const status = JSON.parse(e.data)
      queryClient.setQueryData(['status'], status)
    })

    eventSource.addEventListener('new_alert', (e) => {
      const alert = JSON.parse(e.data)
      // Show toast notification
      // Invalidate alert queries
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
    })

    return () => eventSource.close()
  }, [queryClient])
}
```

**Verification**: System status updates in real-time without polling

---

## Phase 4: Analytics + Configuration (Week 4)

### Analytics Dashboard (3 days)

**Task 4.1: Create analytics endpoint**

File: `backend/api/routes/analytics.py`
```python
@router.get("/analytics/alerts")
async def get_alert_analytics():
    """Get alert trends and patterns"""
    # Query slack_messages collection
    collection = mcp_service.kb.client.get_collection("slack_messages")
    all_alerts = collection.get(limit=1000)

    # Analyze by region, code, time
    # Return aggregated data for charts

    return {
        "by_region": {...},
        "by_code": {...},
        "trends": [...]  # Time series data
    }
```

**Task 4.2: Create charts component**

File: `frontend/src/components/Analytics.tsx`
```typescript
import { LineChart, Line, XAxis, YAxis } from 'recharts'

export function Analytics() {
  const { data } = useQuery({
    queryKey: ['analytics'],
    queryFn: api.getAnalytics
  })

  return (
    <div className="p-8">
      <h2>SRE Intelligence Dashboard</h2>

      <div className="grid grid-cols-2 gap-6">
        <Card>
          <h3>Alert Trends (30 Days)</h3>
          <LineChart data={data?.trends}>
            <Line dataKey="count" stroke="#00D9FF" />
            <XAxis dataKey="date" />
            <YAxis />
          </LineChart>
        </Card>

        <Card>
          <h3>By Region</h3>
          {/* Pie or bar chart */}
        </Card>
      </div>
    </div>
  )
}
```

**Verification**: Charts display real data

---

### Plugin Management (2 days)

**Task 4.3: Plugin management endpoints**

File: `backend/api/routes/plugins.py`
```python
@router.post("/plugins/{plugin_name}/reload")
async def reload_plugin(plugin_name: str):
    """Reload a specific plugin"""
    mcp_service.plugin_loader.load_plugin(plugin_name)
    return {"status": "success", "message": f"Reloaded {plugin_name}"}

@router.get("/plugins/{plugin_name}/tools")
async def get_plugin_tools(plugin_name: str):
    """Get tools from a specific plugin"""
    plugin = mcp_service.plugins.get(plugin_name)
    if not plugin:
        raise HTTPException(404, f"Plugin {plugin_name} not found")

    tools = plugin.get_tools()
    return [{"name": t.name, "description": t.description} for t in tools]
```

**Task 4.4: Plugin management UI**

File: `frontend/src/components/PluginManager.tsx`
```typescript
export function PluginManager() {
  const { data: plugins } = useQuery({
    queryKey: ['plugins'],
    queryFn: api.getPlugins
  })

  return (
    <div className="p-8">
      <h2>Plugin Management</h2>

      {plugins?.map((plugin) => (
        <Card key={plugin.name}>
          <h3>{plugin.name} v{plugin.version}</h3>
          <p>{plugin.tools_count} tools</p>
          <Badge>{plugin.enabled ? 'Enabled' : 'Disabled'}</Badge>
          <Button>View Tools</Button>
          <Button>Reload</Button>
        </Card>
      ))}
    </div>
  )
}
```

**Verification**: Can view and manage plugins

---

## Phase 5: Polish + Deployment (Week 5-6)

### UI Polish (1 week)

**Task 5.1: Add loading states**
- Skeleton loaders for tables
- Spinners for buttons
- Progress bars for long operations

**Task 5.2: Error handling**
- Toast notifications for errors
- Error boundaries
- Retry logic

**Task 5.3: Animations**
- Page transitions
- Command palette slide-in
- Smooth scrolling

**Task 5.4: Mobile responsive**
- Hamburger menu
- Stack layouts
- Touch-friendly

### Deployment (1 week)

**Task 5.5: Create Dockerfile for backend**

File: `backend/Dockerfile`
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Copy backend
COPY backend/ ./backend/
COPY opsmind/ ./opsmind/
COPY plugins/ ./plugins/
COPY core/ ./core/

# Install dependencies
RUN pip install fastapi uvicorn sse-starlette

# Copy pyproject.toml and install
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && poetry install --no-dev

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Task 5.6: Create Dockerfile for frontend**

File: `frontend/Dockerfile`
```dockerfile
FROM node:18 AS builder

WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
```

**Task 5.7: Docker Compose**

File: `docker-compose.yml`
```yaml
version: '3.8'

services:
  backend:
    build: .
    dockerfile: backend/Dockerfile
    ports: ["8000:8000"]
    environment:
      - PYTHONPATH=/app
    volumes:
      - ./opsmind/data:/app/opsmind/data

  frontend:
    build: ./frontend
    ports: ["3000:80"]
    depends_on: [backend]
```

**Verification**: `docker-compose up` runs full stack

---

## Testing Strategy

### Backend Tests
```python
# tests/test_api.py
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_status():
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.json()["status"] in ["healthy", "warning"]

def test_search_servers():
    response = client.post("/api/search/servers", json={"query": "database"})
    assert response.status_code == 200
    assert "results" in response.json()
```

### Frontend Tests
```typescript
// tests/Dashboard.test.tsx
import { render, screen } from '@testing-library/react'
import { Dashboard } from '../components/Dashboard'

test('renders dashboard', () => {
  render(<Dashboard />)
  expect(screen.getByText('TechOpsMind')).toBeInTheDocument()
})
```

### Integration Tests
- Test full flow: search → click → view details
- Test tool execution end-to-end
- Test SSE connection and updates

---

## File Checklist

### Backend Files to Create (15 files)
- [ ] backend/main.py
- [ ] backend/api/mcp_service.py
- [ ] backend/api/models.py
- [ ] backend/api/routes/status.py
- [ ] backend/api/routes/search.py
- [ ] backend/api/routes/tools.py
- [ ] backend/api/routes/plugins.py
- [ ] backend/api/routes/analytics.py
- [ ] backend/api/routes/config.py
- [ ] backend/api/routes/events.py
- [ ] backend/Dockerfile
- [ ] backend/requirements.txt
- [ ] docker-compose.yml
- [ ] tests/test_api.py

### Frontend Files to Create (20+ files)
- [ ] frontend/src/main.tsx
- [ ] frontend/src/App.tsx
- [ ] frontend/src/lib/api-client.ts
- [ ] frontend/src/lib/sse-client.ts
- [ ] frontend/src/hooks/useSSE.ts
- [ ] frontend/src/hooks/useApi.ts
- [ ] frontend/src/components/Dashboard.tsx
- [ ] frontend/src/components/CommandPalette.tsx
- [ ] frontend/src/components/ServerExplorer.tsx
- [ ] frontend/src/components/ServerTable.tsx
- [ ] frontend/src/components/AlertMonitor.tsx
- [ ] frontend/src/components/ToolRunner.tsx
- [ ] frontend/src/components/Analytics.tsx
- [ ] frontend/src/components/PluginManager.tsx
- [ ] frontend/src/components/Settings.tsx
- [ ] frontend/src/components/ui/* (shadcn/ui components)
- [ ] frontend/Dockerfile
- [ ] frontend/nginx.conf
- [ ] frontend/package.json
- [ ] frontend/tailwind.config.js

---

## Success Metrics

### Week 1
- [ ] Backend + Frontend communicate
- [ ] Can fetch and display system status
- [ ] Basic dashboard rendering

### Week 2
- [ ] Command palette works
- [ ] Can search servers
- [ ] Results display in table

### Week 3
- [ ] 33 tools callable from UI
- [ ] SSE connection established
- [ ] Real-time alerts working

### Week 4
- [ ] Analytics dashboard with charts
- [ ] Plugin management functional
- [ ] Configuration panel working

### Week 5-6
- [ ] Production-ready (Docker, Nginx)
- [ ] Tested end-to-end
- [ ] Deployed and accessible

---

## Next Steps

1. **Review this plan** - Validate approach and timeline
2. **Create workspace** - Set up frontend/backend directories
3. **Start Phase 1** - Foundation (Week 1)
4. **Iterate** - Build incrementally with checkpoints
5. **Deploy** - Docker production deployment

**Estimated Timeline**: 5-6 weeks
**Estimated Effort**: 4-6 weeks with 1-2 developers

---

**Plan Status**: ✅ Complete and ready for implementation
**Design Document**: docs/plans/2025-11-06-techopsmind-web-frontend-design.md
**Implementation Plan**: This document
