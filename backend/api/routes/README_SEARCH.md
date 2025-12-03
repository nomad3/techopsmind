# Search API Endpoint

## Overview

The Search API endpoint provides semantic search capabilities over the server inventory using the ChromaDB vector store with 1,545 servers across 6 datacenters.

## Endpoint Details

**URL:** `POST /api/search/servers`

**Content-Type:** `application/json`

**Tags:** `search`

## Request Schema

```json
{
  "query": "string (required)",
  "region": "string | null (optional)",
  "limit": "integer (optional, default: 100)"
}
```

### Parameters

- **query** (required): Natural language search query
  - Example: "database", "application servers in production", "jboss"

- **region** (optional): Filter results by datacenter region
  - Valid values: `NY`, `LD4`, `TY3`, `SG`, `UAT`, `DR`
  - Example: `"LD4"` for London

- **limit** (optional): Maximum number of results to return
  - Default: 100
  - Example: 10 for top 10 matches

## Response Schema

```json
{
  "status": "success",
  "results": [
    {
      "content": "hostname details...",
      "metadata": {
        "hostname": "ppfxidb1",
        "service": "database",
        "region": "LD4",
        "server_type": "database",
        "service_category": "database"
      },
      "relevance_score": 0.95
    }
  ],
  "total": 10
}
```

## Example Usage

### cURL

```bash
# Basic search
curl -X POST http://localhost:8000/api/search/servers \
  -H "Content-Type: application/json" \
  -d '{"query": "database"}'

# Search with region filter
curl -X POST http://localhost:8000/api/search/servers \
  -H "Content-Type: application/json" \
  -d '{"query": "application servers", "region": "LD4"}'

# Search with custom limit
curl -X POST http://localhost:8000/api/search/servers \
  -H "Content-Type: application/json" \
  -d '{"query": "jboss", "limit": 5}'
```

### Python (requests)

```python
import requests

response = requests.post(
    "http://localhost:8000/api/search/servers",
    json={
        "query": "database",
        "region": "LD4",
        "limit": 10
    }
)

data = response.json()
print(f"Found {data['total']} servers")
for result in data['results']:
    print(f"- {result['metadata']['hostname']}: {result['metadata']['service']}")
```

### JavaScript (fetch)

```javascript
const response = await fetch('http://localhost:8000/api/search/servers', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    query: 'database',
    region: 'LD4',
    limit: 10
  })
});

const data = await response.json();
console.log(`Found ${data.total} servers`);
```

## Implementation Details

### Backend Integration

The endpoint integrates with the existing MCP service infrastructure:

1. **Knowledge Base**: Uses `mcp_service.kb.search_inventory()`
2. **Vector Store**: Searches ChromaDB collection with semantic embeddings
3. **Embedding Model**: Uses `all-MiniLM-L6-v2` for query encoding

### Search Capabilities

- **Semantic Search**: Natural language queries (not just exact matches)
- **Regional Filtering**: Filter by datacenter location
- **Relevance Scoring**: Results ranked by semantic similarity
- **Metadata Enrichment**: Each result includes server categorization

### Performance

- Vector store contains 1,545 pre-indexed servers
- Embedding model loaded at startup (~12s load time)
- Query execution: < 1 second typical response time

## Testing

A test script is provided at `backend/test_search_endpoint.py`:

```bash
# Start backend
cd backend
poetry run uvicorn main:app --reload

# In another terminal, run test
cd backend
python test_search_endpoint.py
```

## Related Documentation

- Implementation Plan: `docs/plans/2025-11-06-web-frontend-implementation-plan.md`
- Knowledge Base: `opsmind/knowledge_base.py` (search_inventory method)
- Server Inventory: `docs/data/*-apps.csv` (1,545 servers)

## FastAPI Interactive Docs

When the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
