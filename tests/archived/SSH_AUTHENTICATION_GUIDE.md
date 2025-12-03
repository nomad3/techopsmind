# SSH Authentication Issue & Solution Guide

## Current Situation

**Manual SSH**: ✅ Works (prompts for password interactively)
**Automated SSH** (sshpass): ❌ Fails with "Permission denied"

## Root Cause

The SSH server at `GATEWAY_HOST:2222` appears to **reject automated password authentication** (via `sshpass`) while accepting interactive password entry. This is a common security feature to prevent automated brute-force attacks.

**Evidence**:
- Manual SSH prompts for password → Works ✅
- sshpass with same password → Fails ❌
- All sshpass methods tested (command line, environment variable, file) → All fail ❌

## Solutions

### Option 1: SSH Key-Based Authentication (RECOMMENDED)

This is the standard approach for automated SSH access.

#### Step 1: Generate SSH Key Pair

```bash
# Generate a new SSH key for gateway access
ssh-keygen -t rsa -b 4096 -f ~/.ssh/integral_gateway -N ""
```

#### Step 2: Copy Public Key to Gateway

```bash
# Copy the public key to gateway (will prompt for password)
ssh-copy-id -i ~/.ssh/integral_gateway.pub -p 2222 aguileras@GATEWAY_HOST

# Or manually:
# 1. Get the public key
cat ~/.ssh/integral_gateway.pub

# 2. SSH to gateway manually
ssh -p 2222 aguileras@GATEWAY_HOST

# 3. Add to authorized_keys
mkdir -p ~/.ssh
chmod 700 ~/.ssh
echo "PASTE_PUBLIC_KEY_HERE" >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

#### Step 3: Update .env Configuration

```bash
# Add to .env:
SSH_GATEWAY_KEY_PATH=~/.ssh/integral_gateway
```

#### Step 4: Test SSH Key Access

```bash
# Should connect without password prompt
ssh -i ~/.ssh/integral_gateway -p 2222 aguileras@GATEWAY_HOST 'hostname'
```

#### Step 5: Update ssh_helper.py

Modify `ssh_helper.py` to use SSH key instead of password:

```python
# In execute_command method, change line 99-103:

if self.config.gateway_key_path:
    # Use SSH key
    gateway_ssh_cmd = (
        f"ssh -i {self.config.gateway_key_path} {gateway_ssh_opts} "
        f"{self.config.gateway_user}@{self.config.gateway_host}"
    )
else:
    # Fallback to password (may not work on all servers)
    gateway_ssh_cmd = (
        f"sshpass -p '{self.config.gateway_password}' "
        f"ssh {gateway_ssh_opts} {self.config.gateway_user}@{self.config.gateway_host}"
    )
```

---

### Option 2: Enable SSH Agent Forwarding

If you already have SSH keys set up on the gateway for accessing backup/target servers:

#### Step 1: Add SSH Key to Agent

```bash
# Add your existing SSH key to agent
ssh-add ~/.ssh/id_rsa

# Verify it's loaded
ssh-add -l
```

#### Step 2: Connect with Agent Forwarding

```bash
# Connect to gateway with agent forwarding
ssh -A -p 2222 aguileras@GATEWAY_HOST

# Then from gateway, your keys are available:
ssh backup
ssh ppfximondb2
```

#### Step 3: Update ssh_helper.py

Add `-A` flag for agent forwarding in ssh_helper.py.

---

### Option 3: Request Server Configuration Change

Ask the sysadmin to:
1. Enable `ChallengeResponseAuthentication yes` in `/etc/ssh/sshd_config` on gateway
2. Ensure `PasswordAuthentication yes` is set
3. Restart sshd

This would allow sshpass to work, but is not recommended for security reasons.

---

### Option 4: Interactive SSH Wrapper (Not Recommended)

Create a wrapper that prompts for password each time. Not suitable for automated MCP operations.

---

## Recommended Approach: SSH Keys

**Benefits**:
- ✅ Secure (no passwords in environment/files)
- ✅ Works with automated tools
- ✅ Standard practice for automation
- ✅ No special character escaping issues
- ✅ Can use SSH agent forwarding

**Implementation Steps**:

1. Generate key pair
2. Deploy public key to gateway
3. Update `.env` with `SSH_GATEWAY_KEY_PATH`
4. Update `ssh_helper.py` to support key-based auth
5. Test with `tests/test_ssh_e2e.py`

---

## Quick Start (SSH Keys)

```bash
# 1. Generate key
ssh-keygen -t rsa -b 4096 -f ~/.ssh/integral_gateway -N ""

# 2. Deploy to gateway (will prompt for password ONE TIME)
ssh-copy-id -i ~/.ssh/integral_gateway.pub -p 2222 aguileras@GATEWAY_HOST

# 3. Test
ssh -i ~/.ssh/integral_gateway -p 2222 aguileras@GATEWAY_HOST 'hostname'
# Should work without password prompt

# 4. Update .env
echo "SSH_GATEWAY_KEY_PATH=~/.ssh/integral_gateway" >> .env

# 5. Run tests
poetry run python tests/test_ssh_e2e.py
```

---

## Current Code Changes Needed

### File: `integral_sre/ssh_helper.py`

Add to `SSHConfig` class (~line 31):
```python
@dataclass
class SSHConfig:
    gateway_host: str
    gateway_port: int
    gateway_user: str
    gateway_password: str
    gateway_key_path: Optional[str] = None  # NEW
    backup_host: str
    backup_user: str = "root"

    @classmethod
    def from_env(cls) -> 'SSHConfig':
        return cls(
            gateway_host=os.getenv("SSH_GATEWAY_HOST", "GATEWAY_HOST"),
            gateway_port=int(os.getenv("SSH_GATEWAY_PORT", "2222")),
            gateway_user=os.getenv("SSH_GATEWAY_USER", "aguileras"),
            gateway_password=os.getenv("SSH_GATEWAY_PASSWORD", ""),
            gateway_key_path=os.getenv("SSH_GATEWAY_KEY_PATH"),  # NEW
            backup_host=os.getenv("SSH_BACKUP_HOST", "backup"),
            backup_user=os.getenv("SSH_BACKUP_USER", "root"),
        )
```

Update `execute_command` method (~line 98):
```python
# Build gateway SSH command with key OR password
if self.config.gateway_key_path:
    # Use SSH key (PREFERRED)
    gateway_cmd = (
        f"ssh -i {self.config.gateway_key_path} {gateway_ssh_opts} "
        f"{self.config.gateway_user}@{self.config.gateway_host}"
    )
else:
    # Use password (may fail on security-hardened servers)
    gateway_cmd = (
        f"sshpass -p '{self.config.gateway_password}' "
        f"ssh {gateway_ssh_opts} {self.config.gateway_user}@{self.config.gateway_host}"
    )

# Build full chain
chain_command = (
    f"{gateway_cmd} "
    f"\"ssh {self.config.backup_host} 'sudo su - root -c \\\"ssh {target_host} "
    f"'{self._escape_command(command)}'\\\"'\""
)
```

---

## Decision Required

**Which approach do you prefer?**

1. **SSH Keys** (recommended, automated) - I can implement this now
2. **Keep investigating password auth** - May not be possible due to server security
3. **Hybrid** - Keys for automation, password for manual access

Let me know and I'll implement the solution!
