# Analysis Scripts

**Purpose**: Generate analysis reports from Slack channel data in vector store

**Location**: `/scripts/analysis/`

---

## Available Scripts

### 1. `create_alerts_report.py`

Analyzes critical alerts from #critical-alerts-review

**Usage**:
```bash
poetry run python scripts/analysis/create_alerts_report.py
```

**Generates**: `CRITICAL_ALERTS_REPORT.md` in project root

**Analysis**:
- Alert distribution by region, severity, component
- Top alert codes
- Temporal patterns (hour, day, month)
- Recommendations

---

### 2. `create_app_restarts_report.py`

Analyzes application restart patterns from #apps-ops2

**Usage**:
```bash
poetry run python scripts/analysis/create_app_restarts_report.py
```

**Generates**: `APP_RESTARTS_REPORT.md` in project root

**Analysis**:
- 657 restart events from 6 months
- Top restarted servers
- Restart reasons (deployment, errors, heap, etc.)
- Temporal patterns
- Prevention opportunities

---

### 3. `create_incidents_report.py`

Analyzes incidents from #apps-ops2

**Usage**:
```bash
poetry run python scripts/analysis/create_incidents_report.py
```

**Generates**: `CRITICAL_INCIDENTS_REPORT.md` in project root

**Analysis**:
- 697 incidents identified
- Top incident types
- Regional distribution
- User contributions
- Recommendations

---

### 4. `export_shift_updates.py`

Exports all "Shift Update" messages for analysis

**Usage**:
```bash
poetry run python scripts/analysis/export_shift_updates.py
```

**Generates**:
- `shift_updates_export.json` - Full structured data
- `shift_updates_export.csv` - Excel-friendly format

**Data**:
- 407 shift update messages
- Timestamps, users, full content
- 6 months of data (May - Nov 2025)

---

## Prerequisites

All scripts require:
- ✅ Vector store populated with Slack data
- ✅ `ops_channel_messages` collection (2,776+ entries)
- ✅ `slack_messages` collection (1,000+ entries)

**Check vector store**:
```bash
poetry run python -c "
import chromadb
from chromadb.config import Settings

client = chromadb.PersistentClient(
    path='integral_sre/data/knowledge_base',
    settings=Settings(anonymized_telemetry=False)
)

for col in client.list_collections():
    print(f'{col.name}: {col.count()}')
"
```

---

## Output Location

All scripts generate reports in the project root by default.

**Recommended**: Move generated reports to `docs/` after review:
```bash
mv *REPORT.md docs/
mv shift_updates_export.* exports/
```

---

## Notes

- These are **one-time analysis scripts** created during initial data exploration
- For ongoing analysis, use the built-in MCP tools:
  - `search_ops_messages` - Search ops history
  - `get_ops_insights` - AI-powered insights
  - `run_hourly_ingestion` - Keep data fresh

- Scripts can be re-run anytime to regenerate reports with latest data

---

**Created**: 2025-11-04
**For**: Operational analysis and reporting
