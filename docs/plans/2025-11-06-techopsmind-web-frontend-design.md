# TechOpsMind Web Frontend Design

**Date**: 2025-11-06
**Status**: Design Approved
**Scope**: Comprehensive admin + operations interface
**Timeline**: 4-6 weeks for full implementation

---

## Executive Summary

A comprehensive web-based management interface for TechOpsMind that provides:
- **View & Monitor**: System status, plugins, vector store statistics
- **Query & Search**: All 33 MCP tools accessible via UI
- **Configure & Manage**: Plugin management, ingestion triggers, settings
- **Analyze & Report**: SRE intelligence dashboards and insights

**Key Features**: Command palette (Cmd+K) first, minimal UI, keyboard-driven, real-time where needed.

---

## Technology Stack

### Frontend
- **Framework**: React 18 + TypeScript
- **Styling**: Tailwind CSS
- **UI Components**: shadcn/ui (pre-built, customizable)
- **State Management**:
  - React Query (server state, caching)
  - Zustand (UI state)
- **Build Tool**: Vite
- **Command Palette**: cmdk library
- **Charts**: Recharts or Chart.js
- **Tables**: TanStack Table (virtualized)

### Backend
- **Framework**: FastAPI (Python 3.10+)
- **Real-time**: Server-Sent Events (SSE)
- **Database**: SQLite (user preferences, sessions)
- **CORS**: Enabled for development
- **API Docs**: Automatic (FastAPI OpenAPI)

### Deployment
- **Frontend**: Build → static files
- **Backend**: Uvicorn server
- **Reverse Proxy**: Nginx
- **Container**: Docker + docker-compose

---

## Architecture

### System Diagram

```
┌─────────────────────────────────────────────────────┐
│ React App (Browser)                                  │
│ - Command Palette (cmdk)                            │
│ - Dashboard Components                              │
│ - Real-time Event Listener (SSE)                    │
└──────────────┬──────────────────────────────────────┘
               │ HTTP REST + SSE
┌──────────────▼──────────────────────────────────────┐
│ FastAPI Backend (:8000)                              │
│ - REST API endpoints                                │
│ - SSE event stream                                  │
│ - Direct function calls to MCP                      │
└──────────────┬──────────────────────────────────────┘
               │ Direct Python imports
┌──────────────▼──────────────────────────────────────┐
│ TechOpsMind MCP Server                              │
│ - Plugin system                                     │
│ - 33 MCP tools                                      │
│ - Vector store                                      │
└─────────────────────────────────────────────────────┘
```

### Communication Patterns

**For Queries/Actions**:
- React → HTTP POST → FastAPI → MCP tool → Response
- Polling every 30s for non-critical data

**For Real-Time Updates**:
- FastAPI background task monitors changes
- SSE stream pushes events to browser
- React listens and updates UI

---

## User Interface Design

### Layout Structure

**Minimal View (Default)**:
```
┌─────────────────────────────────────────────────────────────┐
│ TechOpsMind    System: ● Healthy    [⌘K Search]            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Welcome to TechOpsMind                                   │
│                                                             │
│   Press Cmd+K to search anything or use quick actions:     │
│                                                             │
│   [Search Servers] [View Alerts] [System Status]           │
│   [Run Tool] [Analytics Dashboard]                         │
│                                                             │
│   Recent Activity:                                         │
│   • 2m ago: Alert analyzed - LDN high CPU                  │
│   • 5m ago: Queried database servers in NYC                │
│   • 12m ago: Ran get_ops_insights                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Command Palette (⌘K)**:
```
┌─────────────────────────────────────────────────────────────┐
│ > search database_                                          │
│ ─────────────────────────────────────────────────────────── │
│                                                             │
│ 🔍 Search                                                   │
│   → Search servers in inventory                            │
│   → Search alerts by code or region                        │
│   → Search ops messages for incidents                      │
│   → Search knowledge base (Confluence)                     │
│                                                             │
│ 🛠️ Tools (33 available)                                    │
│   → Check server health...                                 │
│   → Analyze alerts with AI...                             │
│   → Query Prometheus...                                    │
│   → Get ops insights...                                    │
│   → Triage service...                                      │
│                                                             │
│ ⚙️ Admin                                                    │
│   → View system status                                     │
│   → Manage plugins                                         │
│   → Trigger ingestion                                      │
│   → View logs                                              │
│                                                             │
│ 📊 Analytics                                                │
│   → SRE Intelligence Dashboard                             │
│   → Alert Trends & Analysis                                │
│   → Infrastructure Map                                     │
│   → Incident Patterns                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## Core Views

### 1. Dashboard (Home)

**Purpose**: High-level overview and quick access

**Components**:
- System status card (health, memory, uptime)
- Plugin status (loaded plugins, tool count)
- Vector store statistics (entries by collection)
- Recent activity feed
- Quick action buttons

**Data Sources**:
- GET /api/status (polled every 30s)
- GET /api/plugins (polled every 60s)
- GET /api/vector-store/stats (polled every 60s)
- SSE /api/events/stream (real-time alerts)

### 2. Server Explorer

**Purpose**: Search and view server inventory

**Features**:
- Full-text search with fuzzy matching
- Filter by region, type, status
- Sortable columns
- Pagination (100 per page)
- Click server → detailed view
- Batch actions (check health on multiple)

**API**:
- POST /api/search/servers
- GET /api/servers/:hostname (details)
- POST /api/tools/check-server-health

### 3. Alert Monitor

**Purpose**: Real-time alert monitoring and analysis

**Features**:
- Live alert stream (SSE)
- Filter by region, severity, code
- Group by error family
- AI analysis on-demand
- Historical trends (charts)

**API**:
- POST /api/search/alerts
- POST /api/tools/analyze-alerts
- GET /api/analytics/alerts
- SSE for new alerts

### 4. Tool Runner

**Purpose**: Execute any of 33 MCP tools with UI

**Features**:
- Dynamic form generation (from tool inputSchema)
- Input validation
- Result display (formatted markdown/JSON)
- Export results
- Save as favorite
- History of runs

**API**:
- POST /api/tools/:tool_name
- GET /api/tools (list all with schemas)

### 5. Analytics Dashboard

**Purpose**: SRE intelligence and insights

**Features**:
- Alert trends over time (line charts)
- Infrastructure heat map
- Top alert codes
- Incident patterns
- Team activity
- Regional distribution

**API**:
- GET /api/analytics/alerts
- GET /api/analytics/incidents
- GET /api/analytics/infrastructure
- POST /api/tools/get-ops-insights

### 6. Plugin Management

**Purpose**: Configure and manage company plugins

**Features**:
- List loaded plugins
- Enable/disable plugins
- View plugin metadata
- See tools per plugin
- Reload plugins
- Add new plugin (advanced)

**API**:
- GET /api/plugins
- POST /api/plugins/:name/enable
- POST /api/plugins/:name/disable
- POST /api/plugins/reload

### 7. Settings & Configuration

**Purpose**: System configuration

**Features**:
- Ingestion scheduling
- Trigger manual ingestion
- View ingestion logs
- API key management
- Theme preferences
- Keyboard shortcuts reference

**API**:
- GET /api/config
- PUT /api/config
- POST /api/ingestion/trigger
- GET /api/ingestion/status

---

## FastAPI Backend Structure

### File Organization

```
backend/
├── main.py                    # FastAPI app, startup
├── api/
│   ├── routes/
│   │   ├── status.py         # System status endpoints
│   │   ├── search.py         # Search endpoints
│   │   ├── tools.py          # MCP tool endpoints (33)
│   │   ├── plugins.py        # Plugin management
│   │   ├── analytics.py      # Analytics endpoints
│   │   ├── config.py         # Configuration
│   │   └── events.py         # SSE endpoints
│   ├── models.py             # Pydantic models
│   └── dependencies.py       # Shared dependencies
├── services/
│   ├── mcp_service.py        # MCP tool wrapper
│   ├── vector_store_service.py
│   ├── plugin_service.py
│   └── sse_manager.py        # SSE event manager
└── requirements.txt
```

### Key Endpoints

**System & Status:**
```python
GET  /api/status
Response: {
  "status": "healthy",
  "memory_mb": 750,
  "uptime_hours": 123,
  "plugins_loaded": 2,
  "tools_available": 35
}

GET  /api/plugins
Response: [{
  "name": "integral",
  "version": "1.0.0",
  "tools_count": 33,
  "enabled": true
}]
```

**Search:**
```python
POST /api/search/servers
Body: {"query": "database", "region": "NYC", "limit": 100}
Response: {
  "results": [{
    "hostname": "db-prod-01",
    "region": "NYC",
    "type": "database",
    "cpu": 45,
    "memory": 62
  }],
  "total": 348
}
```

**Tool Execution:**
```python
POST /api/tools/check-server-health
Body: {"hostname": "db-prod-01"}
Response: {
  "status": "success",
  "data": {
    "hostname": "db-prod-01",
    "cpu": 45,
    "memory": 62,
    "status": "healthy",
    "recommendations": [...]
  }
}
```

**Real-Time Events:**
```python
GET /api/events/stream
SSE Stream:
event: new_alert
data: {"region": "LDN", "code": "FCC-XX-008", "service": "web-prod-01"}

event: ingestion_complete
data: {"messages": 63, "status": "success"}

event: system_status
data: {"memory_mb": 755, "cpu_percent": 12}
```

---

## React Frontend Structure

### File Organization

```
frontend/
├── src/
│   ├── components/
│   │   ├── ui/              # shadcn/ui components
│   │   ├── CommandPalette.tsx
│   │   ├── Dashboard.tsx
│   │   ├── ServerExplorer.tsx
│   │   ├── AlertMonitor.tsx
│   │   ├── ToolRunner.tsx
│   │   ├── Analytics.tsx
│   │   └── Settings.tsx
│   ├── hooks/
│   │   ├── useApi.ts        # React Query hooks
│   │   ├── useSSE.ts        # SSE connection
│   │   └── useCommandPalette.ts
│   ├── lib/
│   │   ├── api-client.ts    # Fetch wrapper
│   │   ├── sse-client.ts    # SSE client
│   │   └── utils.ts
│   ├── types/
│   │   └── api.ts           # TypeScript types
│   ├── App.tsx
│   └── main.tsx
├── package.json
├── tailwind.config.js
└── vite.config.ts
```

### Key Components

**Command Palette** (using cmdk):
```typescript
// CommandPalette.tsx
import { Command } from "cmdk"

- Fuzzy search across all actions
- Keyboard navigation (↑↓ Enter Esc)
- Grouped by category
- Recent items prioritized
- Keyboard shortcuts displayed
```

**Data Table** (using shadcn/ui Table + TanStack Table):
```typescript
// ServerTable.tsx
- Sortable columns
- Filterable
- Virtualized (handles 10,000+ rows)
- Row actions (click → details)
- Bulk select
```

**SSE Hook**:
```typescript
// hooks/useSSE.ts
useEffect(() => {
  const eventSource = new EventSource('/api/events/stream')

  eventSource.addEventListener('new_alert', (e) => {
    const alert = JSON.parse(e.data)
    showToast(alert)
    refetchAlerts()
  })

  return () => eventSource.close()
}, [])
```

---

## Implementation Phases

### Phase 1: Foundation (Week 1)
**Tasks**:
- Set up React + Vite project
- Install dependencies (shadcn/ui, cmdk, React Query)
- Create FastAPI backend skeleton
- Basic API: /status, /plugins, /vector-store/stats
- Wire up one endpoint end-to-end
- Deploy to localhost

**Deliverable**: Working foundation (backend + frontend communicate)

### Phase 2: Core Features (Week 2)
**Tasks**:
- Implement command palette
- Create Dashboard view
- Add Server Explorer (search + table)
- Implement 5-10 key tool endpoints
- Basic styling with Tailwind

**Deliverable**: Can search servers and run basic tools

### Phase 3: All Tools + Real-Time (Week 3)
**Tasks**:
- Wire up all 33 MCP tool endpoints
- Implement SSE for alerts
- Add Alert Monitor view
- Tool Runner with dynamic forms
- Polling for stats

**Deliverable**: All tools accessible, real-time alerts working

### Phase 4: Analytics + Config (Week 4)
**Tasks**:
- Analytics dashboard with charts
- Plugin management UI
- Configuration panel
- Ingestion triggers
- Settings page

**Deliverable**: Full admin capabilities

### Phase 5: Polish + Deploy (Week 5-6)
**Tasks**:
- UI polish (animations, loading states)
- Error handling
- Mobile responsive
- Performance optimization
- Docker deployment
- Testing

**Deliverable**: Production-ready web app

---

## Key Features Detail

### Command Palette (⌘K)

**Functionality**:
- Open with Cmd+K (or Ctrl+K on Windows)
- Type to search across:
  - Server names
  - Alert codes
  - Tool names
  - Actions
- Fuzzy matching
- Keyboard navigation
- Recent items shown first
- Categorized results

**Implementation**:
- Library: `cmdk` by Pacocoursey
- Shortcuts: `⌘K` to open, `Esc` to close, arrows to navigate
- Search: Fuse.js for fuzzy matching
- Categories: Search, Tools, Admin, Analytics

### Real-Time Alerts (SSE)

**Server Side** (FastAPI):
```python
from sse_starlette.sse import EventSourceResponse
import asyncio

@app.get("/api/events/stream")
async def event_stream():
    async def generate():
        while True:
            # Check for new alerts
            new_alerts = check_new_alerts()
            if new_alerts:
                yield {
                    "event": "new_alert",
                    "data": json.dumps(new_alerts)
                }

            # System status every 10s
            yield {
                "event": "status",
                "data": json.dumps(get_status())
            }

            await asyncio.sleep(10)

    return EventSourceResponse(generate())
```

**Client Side** (React):
```typescript
const useSSE = () => {
  useEffect(() => {
    const es = new EventSource('/api/events/stream')

    es.addEventListener('new_alert', (e) => {
      const alert = JSON.parse(e.data)
      toast.warning(alert.message)
    })

    es.addEventListener('status', (e) => {
      setSystemStatus(JSON.parse(e.data))
    })

    return () => es.close()
  }, [])
}
```

---

## Data Flow Examples

### Example 1: User Searches for Servers

```
1. User types "database nyc" in command palette
2. React debounces 300ms
3. Calls: POST /api/search/servers {query: "database nyc"}
4. FastAPI receives, calls: kb.search_inventory("database nyc", region="NYC")
5. Vector store returns 348 results
6. FastAPI formats as JSON
7. React Query caches response
8. UI renders table with results
9. User clicks "db-prod-01"
10. Detail view opens with full info
```

### Example 2: Real-Time Alert

```
1. Slack webhook triggers alert
2. Hourly ingestion runs
3. New alert added to vector store
4. FastAPI background task detects change
5. SSE sends event: {event: "new_alert", data: {...}}
6. React SSE hook receives
7. Toast notification appears
8. Alert list refreshes
9. Badge count updates
```

### Example 3: Running a Tool

```
1. User opens command palette (⌘K)
2. Types "check health"
3. Selects "Check Server Health"
4. Modal opens with form: [hostname input]
5. User enters "db-prod-01"
6. Clicks "Run"
7. POST /api/tools/check-server-health {hostname: "db-prod-01"}
8. FastAPI calls: mcp_server.handle_check_server_health(...)
9. Tool executes, checks Prometheus + SSH
10. Returns health data
11. UI displays formatted results
12. Option to export or run again
```

---

## Technical Specifications

### API Response Format

**Standard Success**:
```json
{
  "status": "success",
  "data": { ... },
  "timestamp": "2025-11-06T14:30:00Z"
}
```

**Standard Error**:
```json
{
  "status": "error",
  "error": "HostnameNotFound",
  "message": "Server db-prod-99 not found in inventory",
  "timestamp": "2025-11-06T14:30:00Z"
}
```

### React Query Setup

```typescript
const { data, isLoading, error } = useQuery({
  queryKey: ['servers', query],
  queryFn: () => api.searchServers(query),
  staleTime: 30000, // 30s cache
  refetchInterval: 60000 // Refresh every minute
})
```

### State Management

**Server State** (React Query):
- API responses
- Caching strategy
- Auto-refetch intervals
- Optimistic updates

**UI State** (Zustand):
```typescript
const useStore = create((set) => ({
  commandPaletteOpen: false,
  currentPlugin: "integral",
  theme: "dark",
  toggleCommandPalette: () => set((s) => ({
    commandPaletteOpen: !s.commandPaletteOpen
  }))
}))
```

---

## Deployment Architecture

### Development
```
Terminal 1: cd backend && uvicorn main:app --reload --port 8000
Terminal 2: cd frontend && npm run dev
Browser: http://localhost:5173 (Vite dev server)
```

### Production
```
Docker Compose:
├── FastAPI (backend:8000)
├── React (built → static files)
└── Nginx (reverse proxy :80)
    ├── / → static files
    └── /api → backend:8000
```

**docker-compose.yml**:
```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    ports: ["8000:8000"]
    environment:
      - PYTHONPATH=/app
    volumes:
      - ./opsmind:/app/opsmind
      - ./plugins:/app/plugins

  frontend:
    build: ./frontend
    ports: ["80:80"]
    depends_on: [backend]
```

---

## Effort Estimation

### By Phase
- Phase 1 (Foundation): 1 week
- Phase 2 (Core Features): 1 week
- Phase 3 (All Tools + Real-time): 1 week
- Phase 4 (Analytics + Config): 1 week
- Phase 5 (Polish + Deploy): 1-2 weeks

**Total: 5-6 weeks**

### By Component
- FastAPI backend: 2 weeks
- React frontend: 2-3 weeks
- Integration & testing: 1 week
- Polish & deployment: 1 week

---

## Success Criteria

### Functional
- [ ] All 33 MCP tools callable via UI
- [ ] Search works across all vector store collections
- [ ] Real-time alerts update within 5 seconds
- [ ] Command palette finds anything
- [ ] Plugin management working

### Performance
- [ ] Page load <2s
- [ ] Search results <500ms
- [ ] Tool execution <3s
- [ ] No memory leaks in browser
- [ ] Handles 10,000+ table rows

### UX
- [ ] Command palette is primary workflow
- [ ] Keyboard shortcuts for everything
- [ ] Clean, minimal interface
- [ ] Responsive on mobile
- [ ] Accessible (WCAG AA)

---

## Next Steps

1. **Review & Approve**: Validate this design
2. **Set Up**: Create workspace for frontend development
3. **Phase 1**: Build foundation (backend + frontend skeleton)
4. **Iterate**: Build features incrementally
5. **Deploy**: Docker + Nginx setup

**Estimated Delivery**: 5-6 weeks for full platform

---

**Design Status**: ✅ Approved and documented
**Ready for**: Implementation planning
**See also**: Landing page design (docs/plans/2025-11-06-techopsmind-landing-page-design.md)
