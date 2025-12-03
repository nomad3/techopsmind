# Fast-Track Refactoring Plan - OpsMind

**Date**: 2025-11-06
**Timeline**: 1 week (24-32 hours)
**Goal**: Company-agnostic platform for multiple internal companies
**Approach**: Break everything, move fast

---

## Decisions Made

1. ✅ **Purpose**: Support multiple internal companies (not external SaaS)
2. ✅ **Timeline**: 1 week (faster than 2-3 weeks)
3. ✅ **Security**: Pragmatic (input validation + API keys, skip RBAC/Vault)
4. ✅ **Compatibility**: Breaking changes OK (new branch)
5. ✅ **Branding**: OpsMind (rebrand from Integral SRE)
6. ✅ **License**: Proprietary

---

## Fast-Track Plan (1 Week)

### Day 1: Core Framework + Rebranding (6-8 hours)

**Morning (4 hours): Rebranding**
1. Rename `integral_sre/` → `opsmind/`
2. Update all imports
3. Update package name in pyproject.toml
4. Update all documentation
5. Update dashboard imports

**Afternoon (3-4 hours): Plugin System**
1. Create `core/plugins/base.py` (plugin interface - 100 lines)
2. Create `core/plugins/loader.py` (plugin loader - 150 lines)
3. Create `core/config/models.py` (Pydantic config - 100 lines)
4. Test plugin loading works

**Deliverable**: OpsMind core framework with working plugin system

---

### Day 2: Extract Core Components (6-8 hours)

**Morning (4 hours): Core Utilities**
1. Create `core/monitoring/base.py` (base classes - 150 lines)
2. Create `core/utils/prometheus.py` (generic client - 120 lines)
3. Create `core/vector_store.py` (generic wrapper - 200 lines)
4. Create `core/ssh_manager.py` (generic SSH - 150 lines)

**Afternoon (3-4 hours): Refactor MCP Server**
1. Split `mcp_server.py`:
   - Keep framework logic in `core/mcp_server.py`
   - Move tool definitions to plugins
2. Implement plugin-based tool registration
3. Test core MCP server loads plugins

**Deliverable**: Core framework with base classes and utilities

---

### Day 3: Create Integral Plugin (6-8 hours)

**Morning (4 hours): Plugin Structure**
1. Create `plugins/integral/` directory structure
2. Create `plugin.yaml` (metadata)
3. Move hostname parsing → `hostname_parser.py`
4. Move alert patterns → `alert_patterns.py`
5. Move thresholds → `monitoring_config.py`

**Afternoon (3-4 hours): Migrate Tools**
1. Create `plugins/integral/tools/` directory
2. Move infrastructure tools (5 tools)
3. Move alert tools (4 tools)
4. Move vector store tools (10 tools)
5. Implement `IntegralPlugin` class

**Deliverable**: Integral plugin with all 33 tools

---

### Day 4: Complete Migration + Security (6-8 hours)

**Morning (4 hours): Finish Tool Migration**
1. Move remaining tools (14 tools)
2. Test all 33 tools work via plugin
3. Fix any import errors
4. Verify vector store works

**Afternoon (3-4 hours): Pragmatic Security**
1. Create `core/security/validators.py` (input validation - 80 lines)
2. Add validation to all tool handlers
3. Create `core/security/api_key.py` (simple API key auth - 50 lines)
4. Test with malicious inputs

**Deliverable**: Complete Integral plugin + basic security

---

### Day 5: Template Plugin + Testing (4-6 hours)

**Morning (3 hours): Template Plugin**
1. Create `plugins/template/` directory
2. Copy Integral plugin structure
3. Replace Integral-specific code with TODOs
4. Create README.md with instructions
5. Create `plugin.yaml.example`

**Afternoon (2-3 hours): Testing**
1. Run full test suite
2. Test Integral plugin end-to-end
3. Test creating new plugin from template
4. Fix any issues

**Deliverable**: Template plugin + passing tests

---

### Day 6-7: Documentation + Polish (6-8 hours)

**Day 6 (4 hours): Documentation**
1. Update README.md (OpsMind, plugin architecture)
2. Create PLUGIN_DEVELOPMENT_GUIDE.md
3. Update CLAUDE.md for new structure
4. Create DEPLOYMENT.md

**Day 7 (3-4 hours): Polish + Demo**
1. Create example plugin (AWS monitoring)
2. Setup wizard (`cli/setup_plugin.py`)
3. Create demo video/screenshots
4. Final testing

**Deliverable**: Production-ready OpsMind platform

---

## Simplified Architecture

```
opsmind/
├── core/                      # Company-agnostic
│   ├── mcp_server.py         # Main MCP server
│   ├── plugins/
│   │   ├── base.py           # SREPlugin interface
│   │   └── loader.py         # Plugin loader
│   ├── config/
│   │   └── models.py         # Pydantic config
│   ├── monitoring/
│   │   └── base.py           # MonitoringBase class
│   ├── security/
│   │   ├── validators.py     # Input validation
│   │   └── api_key.py        # Simple auth
│   └── utils/
│       ├── prometheus.py     # Generic Prometheus
│       ├── vector_store.py   # Generic ChromaDB
│       └── ssh.py            # Generic SSH manager
│
├── plugins/
│   ├── integral/             # Integral-specific
│   │   ├── __init__.py       # IntegralPlugin
│   │   ├── plugin.yaml
│   │   ├── config.yaml
│   │   ├── hostname_parser.py
│   │   ├── alert_patterns.py
│   │   ├── monitoring_config.py
│   │   ├── tools/            # All 33 tools
│   │   └── data/
│   │
│   └── template/             # Template for new companies
│       ├── README.md
│       ├── plugin.yaml.example
│       └── ... (copy of integral, genericized)
│
├── cli/
│   └── setup_plugin.py       # Plugin setup wizard
│
└── config/
    ├── default.yaml          # Default config
    └── integral.yaml         # Integral-specific config
```

---

## Rebranding Checklist

### Package Rename
- [ ] `integral_sre/` → `opsmind/`
- [ ] Update all imports
- [ ] Update pyproject.toml: `name = "opsmind"`
- [ ] Update entry point: `opsmind-server = "opsmind.mcp_server:main"`

### Repository
- [ ] Update README.md title
- [ ] Update all documentation headers
- [ ] Update dashboard imports
- [ ] Update test imports

### Configuration
- [ ] Rename config files
- [ ] Update logger names
- [ ] Update server name in MCP

---

## Pragmatic Security (4 hours total)

### Input Validation (2 hours)
```python
# core/security/validators.py

class Validators:
    @staticmethod
    def hostname(value: str) -> str:
        """Validate hostname (prevent command injection)"""
        if not re.match(r'^[a-zA-Z0-9\-_.]+$', value):
            raise ValueError("Invalid hostname")
        return value

    @staticmethod
    def promql(query: str) -> str:
        """Validate PromQL (prevent injection)"""
        # Block dangerous patterns
        forbidden = ['__', 'system']
        for pattern in forbidden:
            if pattern in query:
                raise ValueError(f"Forbidden: {pattern}")
        return query

    @staticmethod
    def file_path(path: str, base: str) -> str:
        """Validate path (prevent traversal)"""
        resolved = Path(path).resolve()
        if not str(resolved).startswith(base):
            raise ValueError("Path outside allowed directory")
        return str(resolved)
```

### API Key Auth (2 hours)
```python
# core/security/api_key.py

class APIKeyAuth:
    """Simple API key authentication"""

    def __init__(self):
        self.valid_keys = self._load_keys()

    def _load_keys(self) -> Set[str]:
        """Load API keys from environment"""
        keys_str = os.getenv("API_KEYS", "")
        return set(k.strip() for k in keys_str.split(",") if k.strip())

    def validate(self, api_key: str) -> bool:
        """Check if API key is valid"""
        return api_key in self.valid_keys

# Apply to MCP server (optional, for remote access only)
```

**Skip**:
- ❌ RBAC (complex, not needed for internal use)
- ❌ Vault (use environment variables for internal)
- ❌ Encryption at rest (can add later if needed)
- ❌ SSO (internal companies use direct access)

---

## Implementation Order (Optimized for Speed)

### Day 1: Foundation
1. Rebrand to OpsMind (4 hours)
2. Create plugin base + loader (3 hours)

### Day 2: Core Extraction
1. Create base classes (4 hours)
2. Generic utilities (3 hours)

### Day 3: Plugin Migration
1. Create Integral plugin structure (4 hours)
2. Migrate first 10 tools (3 hours)

### Day 4: Complete Migration
1. Migrate remaining 23 tools (4 hours)
2. Add input validation (3 hours)

### Day 5: Template + Testing
1. Create template plugin (2 hours)
2. Full system testing (3 hours)

**Total: 32 hours (1 week at ~6 hours/day)**

---

## Success Criteria (Simplified)

### Technical
- ✅ Core has zero company-specific code
- ✅ Integral works via plugin (all 33 tools)
- ✅ New company can create plugin in <8 hours (realistic)
- ✅ Input validation prevents injection attacks
- ✅ Tests pass

### Business
- ✅ Can deploy to second internal company in <1 day
- ✅ Extensible for future companies
- ✅ Proprietary license protected
- ✅ Production-ready quality

---

## Let's Start!

**Current branch**: `refactor/company-agnostic` ✅
**Next**: Begin Day 1 - Rebranding + Plugin Framework

**Ready to implement?**

I can start with:
1. Rename `integral_sre/` → `opsmind/`
2. Update all imports and references
3. Create plugin base class
4. Create plugin loader

This will take ~6-8 hours. Shall I proceed?
