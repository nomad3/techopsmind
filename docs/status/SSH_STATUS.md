# SSH Tools Status - Work in Progress

**Last Updated**: 2025-11-03
**Status**: ⚠️ Implemented but Not Functional
**Blocker**: Multi-hop authentication issue

---

## Current Status

### ✅ What's Implemented

**SSH Tools (4 total)**:
1. `test_ssh_connection` - Test SSH connectivity to target server
2. `execute_remote_command` - Execute commands on target server
3. `tail_remote_log` - Tail log files from target server
4. `execute_on_inventory` - Search inventory + execute on multiple servers

**SSH Helper Module** (`integral_sre/ssh_helper.py`):
- Multi-hop SSH implementation (Gateway → Backup → Target)
- Legacy SSH algorithm support
- Password-based authentication
- Command escaping for nested shells
- Error handling and logging

**Test Framework**:
- `tests/test_ssh_e2e.py` - End-to-end connectivity test
- `tests/test_ssh_diagnostic.py` - Step-by-step diagnostics
- `tests/ssh_test.exp` - Expect-based automated testing
- `tests/ssh_backup_test.exp` - Backup hop testing
- `tests/manual_ssh_test.sh` - Manual test script

**Vector Store Integration**:
- 1,545 servers indexed and searchable
- Inventory-aware SSH execution ready
- Semantic search for bulk operations

### ❌ What's Not Working

**Multi-Hop SSH Chain**:
- ✅ Step 1 (Gateway): Connection successful (hostname: nycgateway1)
- ✅ Step 1.5 (Root on Gateway): Can become root with sudo
- ❌ Step 2 (Backup): Host key verification failure

**Error Message**:
```
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
ED25519 host key for backup has changed and you have requested strict checking.
Host key verification failed.
```

---

## Root Cause

**Issue**: Root user's `~/.ssh/known_hosts` on gateway (nycgateway1) has a stale host key for the "backup" host.

**Why it happens**: The backup host's SSH key was regenerated at some point, but the old key is still in root's known_hosts file on the gateway.

**Impact**: SSH from gateway (as root) to backup host fails with host key verification error.

---

## Solution

### Option 1: Fix known_hosts on Gateway (Recommended)

**Requires sysadmin access to gateway**:

```bash
# SSH to gateway manually
ssh -p 2222 aguileras@GATEWAY_HOST

# Become root
sudo su -

# Remove stale backup host key
ssh-keygen -R backup

# Or edit known_hosts and remove line 290
vi /root/.ssh/known_hosts
# Delete line 290 (the offending backup key)

# Test connection
ssh backup hostname
# Should prompt to accept new host key
```

### Option 2: Disable StrictHostKeyChecking for Root (Quick Fix)

**Add to root's SSH config on gateway**:

```bash
# SSH to gateway, become root
sudo su -

# Create/edit SSH config
cat >> /root/.ssh/config <<EOF
Host backup
    StrictHostKeyChecking no
    UserKnownHostsFile /dev/null
EOF

# Test
ssh backup hostname
```

### Option 3: Update ssh_helper.py to Pass StrictHostKeyChecking (Temporary)

Modify the SSH chain command to disable strict checking for all hops:

```python
# In ssh_helper.py, update the chain command:
chain_command = (
    f"{gateway_cmd} "
    f"\"ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null {self.config.backup_host} "
    f"'sudo su - root -c \\\"ssh -o StrictHostKeyChecking=no {target_host} '{self._escape_command(command)}'\\\"'\""
)
```

**Note**: This bypasses host key verification (less secure, but functional).

---

## Test Results

### Diagnostic Test Output

```
✅ Gateway connection: Works (hostname: nycgateway1)
✅ Can become root: sudo su - root successful
✅ User aguileras has SSH keys: ~/.ssh/id_rsa exists
❌ Backup hop: Host key verification failure
```

### Authentication Methods Tested

| Method | Result | Notes |
|--------|--------|-------|
| sshpass -p password | ❌ Rejected | Server rejects automated password auth |
| expect script | ✅ Gateway works | Can connect to gateway, fails at backup hop |
| Manual SSH | ✅ Works | Interactive password entry accepted |
| SSH keys | ❓ Not tested | User confirmed password-only setup |

---

## Why SSH Tools Are Marked WIP

1. **Authentication blocker**: Can't fully automate the multi-hop chain
2. **Host key issue**: Known_hosts conflict on gateway (root user)
3. **Requires manual intervention**: Sysadmin access to gateway needed
4. **Not production-safe**: Would fail in automated MCP operations

---

## Impact on MCP Server

### Tools Affected (4 SSH tools):

| Tool | Impact | Workaround |
|------|--------|------------|
| `test_ssh_connection` | Cannot test connectivity | Use monitoring tools instead |
| `execute_remote_command` | Cannot run remote commands | Use Prometheus metrics |
| `tail_remote_log` | Cannot fetch logs | Access via FXLog Viewer (http://data/domainMonitor/index.jsp) |
| `execute_on_inventory` | Cannot do bulk operations | Use monitoring dashboards |

### Tools Working (21 production tools):

- ✅ Infrastructure monitoring (5) - Prometheus-based
- ✅ Alert intelligence (4)
- ✅ Infrastructure knowledge (3)
- ✅ Knowledge & Ops (4)
- ✅ Monitoring URLs (3)
- ✅ OpsGenie integration (2)

**Production Impact**: Minimal - monitoring works via Prometheus, SSH is backup access method

---

## Timeline to Resolution

### Quick Fix (1 hour - Requires Gateway Access):
```bash
# Option 2: Disable strict checking for root
sudo su -
echo "Host backup\n    StrictHostKeyChecking no" >> /root/.ssh/config
```

### Proper Fix (1 day - Requires Coordination):
1. Get sysadmin to update root's known_hosts on gateway
2. Test full chain
3. Update ssh_helper.py if needed
4. Run test suite
5. Mark SSH tools as production-ready

---

## For Future Development

When SSH is fixed:
1. Run `poetry run python tests/test_ssh_e2e.py`
2. Should see 100% success rate
3. Update README.md: SSH tools → Production status
4. Update RUNBOOK.md: Remove WIP flag
5. Update version to 0.7.0

---

## Current Workarounds

**For Operations**:
- Use **Prometheus-based monitoring** (works without SSH)
- Access logs via **FXLog Viewer**: http://data/domainMonitor/index.jsp
- Use **Nagios/Zenoss** for alerts
- Use **monitoring dashboards** (Grafana, etc.)

**For Development**:
- SSH tools are coded and ready
- Just waiting for authentication fix
- All logic is correct, just auth blocking

---

**Document Version**: 1.0
**Status**: SSH tools exist but are not production-ready
**Production Tools**: 21/25 (84% functional)
**Recommendation**: Use Prometheus-based monitoring until SSH is resolved
