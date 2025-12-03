"""
SSH Helper Module

Handles SSH connections through jump host/gateway infrastructure.
Supports multi-hop SSH: Gateway → Backup → Target Server

Flow:
1. SSH to gateway machine (with legacy SSH algorithms)
2. SSH from gateway to backup machine
3. Sudo to root on backup machine
4. SSH from backup (as root) to target server
5. Execute commands on target server

Security:
- Credentials loaded from environment variables
- Passwords NOT hardcoded in source code
- SSH keys preferred when available
"""

import os
import subprocess
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import time

logger = logging.getLogger(__name__)


@dataclass
class SSHConfig:
    """SSH configuration"""
    gateway_host: str
    gateway_port: int
    gateway_user: str
    gateway_password: str
    backup_host: str
    backup_user: str = "root"

    @classmethod
    def from_env(cls) -> 'SSHConfig':
        """Load SSH configuration from environment variables"""
        return cls(
            gateway_host=os.getenv("SSH_GATEWAY_HOST"),
            gateway_port=int(os.getenv("SSH_GATEWAY_PORT", "2222")),
            gateway_user=os.getenv("SSH_GATEWAY_USER"),
            gateway_password=os.getenv("SSH_GATEWAY_PASSWORD"),
            backup_host=os.getenv("SSH_BACKUP_HOST", "backup"),
            backup_user=os.getenv("SSH_BACKUP_USER", "root"),
        )


class SSHJumpHost:
    """
    SSH Jump Host Helper

    Manages SSH connections through gateway and backup hosts to reach target servers.
    """

    def __init__(self, config: Optional[SSHConfig] = None):
        self.config = config or SSHConfig.from_env()
        self._validate_config()

    def _validate_config(self):
        """Validate SSH configuration"""
        if not self.config.gateway_password:
            logger.warning("SSH_GATEWAY_PASSWORD not set in environment - SSH operations will fail")

        if not self.config.gateway_host:
            raise ValueError("SSH_GATEWAY_HOST is required")

    def execute_command(self, target_host: str, command: str, timeout: int = 30) -> Dict[str, Any]:
        """
        Execute a command on target host through jump hosts

        Args:
            target_host: Target server hostname (e.g., ppfxidb1, npfxiapp2)
            command: Command to execute on target server
            timeout: Command timeout in seconds

        Returns:
            Dict with stdout, stderr, exit_code, success
        """
        try:
            # Build SSH command chain
            # Step 1: SSH to gateway with legacy algorithms
            gateway_ssh_opts = (
                f"-p {self.config.gateway_port} "
                f"-o KexAlgorithms=+diffie-hellman-group1-sha1 "
                f"-o HostKeyAlgorithms=+ssh-rsa "
                f"-o StrictHostKeyChecking=no "
                f"-o ConnectTimeout=10 "
                f"-o ServerAliveInterval=60"
            )

            # Step 2: Build the command chain
            # Gateway → Backup → Target
            chain_command = (
                f"sshpass -p '{self.config.gateway_password}' ssh {gateway_ssh_opts} "
                f"{self.config.gateway_user}@{self.config.gateway_host} "
                f"\"ssh {self.config.backup_host} 'sudo su - root -c \\\"ssh {target_host} "
                f"'{self._escape_command(command)}'\\\"'\""
            )

            logger.debug(f"Executing command on {target_host} through jump hosts")

            # Execute command
            result = subprocess.run(
                chain_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            success = result.returncode == 0

            if not success:
                logger.warning(f"Command failed on {target_host}: exit_code={result.returncode}")

            return {
                "stdout": result.stdout.strip(),
                "stderr": result.stderr.strip(),
                "exit_code": result.returncode,
                "success": success,
                "target_host": target_host,
                "command": command
            }

        except subprocess.TimeoutExpired:
            logger.error(f"Command timeout on {target_host} after {timeout}s")
            return {
                "stdout": "",
                "stderr": f"Command timeout after {timeout}s",
                "exit_code": -1,
                "success": False,
                "target_host": target_host,
                "command": command
            }
        except Exception as e:
            logger.error(f"SSH execution failed for {target_host}: {e}")
            return {
                "stdout": "",
                "stderr": str(e),
                "exit_code": -1,
                "success": False,
                "target_host": target_host,
                "command": command
            }

    def execute_commands_batch(self, target_host: str, commands: List[str], timeout: int = 30) -> List[Dict[str, Any]]:
        """
        Execute multiple commands on target host

        Args:
            target_host: Target server hostname
            commands: List of commands to execute
            timeout: Timeout per command

        Returns:
            List of result dicts
        """
        results = []
        for command in commands:
            result = self.execute_command(target_host, command, timeout)
            results.append(result)

            # If command fails, stop execution
            if not result["success"]:
                logger.warning(f"Command failed, stopping batch execution: {command}")
                break

        return results

    def _escape_command(self, command: str) -> str:
        """Escape command for nested SSH execution"""
        # Escape single quotes and backslashes for nested shell execution
        escaped = command.replace("\\", "\\\\").replace("'", "\\'")
        return escaped

    def test_connection(self, target_host: str) -> bool:
        """
        Test SSH connectivity to target host

        Args:
            target_host: Target server to test

        Returns:
            True if connection successful
        """
        result = self.execute_command(target_host, "hostname", timeout=10)

        if result["success"]:
            logger.info(f"SSH connection to {target_host} successful: {result['stdout']}")
            return True
        else:
            logger.error(f"SSH connection to {target_host} failed: {result['stderr']}")
            return False

    def check_disk_usage(self, target_host: str, partition: str = "/") -> Optional[Dict[str, Any]]:
        """
        Check disk usage on target host

        Args:
            target_host: Target server
            partition: Partition to check (default: /)

        Returns:
            Dict with disk usage info or None if failed
        """
        command = f"df -h {partition} | tail -1 | awk '{{print $2,$3,$4,$5}}'"
        result = self.execute_command(target_host, command)

        if result["success"]:
            parts = result["stdout"].split()
            if len(parts) == 4:
                return {
                    "partition": partition,
                    "total": parts[0],
                    "used": parts[1],
                    "available": parts[2],
                    "use_percent": int(parts[3].rstrip('%')),
                    "target_host": target_host
                }

        return None

    def check_process_running(self, target_host: str, process_name: str) -> bool:
        """
        Check if a process is running on target host

        Args:
            target_host: Target server
            process_name: Process name to check

        Returns:
            True if process is running
        """
        command = f"pgrep -f {process_name}"
        result = self.execute_command(target_host, command)

        return result["success"] and result["stdout"].strip() != ""

    def get_load_average(self, target_host: str) -> Optional[Dict[str, float]]:
        """
        Get system load average on target host

        Args:
            target_host: Target server

        Returns:
            Dict with load averages (1min, 5min, 15min) or None if failed
        """
        command = "cat /proc/loadavg | awk '{print $1,$2,$3}'"
        result = self.execute_command(target_host, command)

        if result["success"]:
            parts = result["stdout"].split()
            if len(parts) == 3:
                return {
                    "load_1min": float(parts[0]),
                    "load_5min": float(parts[1]),
                    "load_15min": float(parts[2]),
                    "target_host": target_host
                }

        return None

    def get_memory_info(self, target_host: str) -> Optional[Dict[str, Any]]:
        """
        Get memory information on target host

        Args:
            target_host: Target server

        Returns:
            Dict with memory info or None if failed
        """
        command = "free -m | grep Mem | awk '{print $2,$3,$4}'"
        result = self.execute_command(target_host, command)

        if result["success"]:
            parts = result["stdout"].split()
            if len(parts) == 3:
                total_mb = int(parts[0])
                used_mb = int(parts[1])
                free_mb = int(parts[2])

                return {
                    "total_mb": total_mb,
                    "used_mb": used_mb,
                    "free_mb": free_mb,
                    "used_percent": round((used_mb / total_mb) * 100, 1),
                    "target_host": target_host
                }

        return None

    def tail_log(self, target_host: str, log_path: str, lines: int = 50) -> Optional[str]:
        """
        Tail a log file on target host

        Args:
            target_host: Target server
            log_path: Path to log file
            lines: Number of lines to tail

        Returns:
            Log content or None if failed
        """
        command = f"tail -n {lines} {log_path}"
        result = self.execute_command(target_host, command, timeout=10)

        if result["success"]:
            return result["stdout"]

        return None

    def check_service_status(self, target_host: str, service_name: str) -> Optional[Dict[str, Any]]:
        """
        Check systemd service status on target host

        Args:
            target_host: Target server
            service_name: Service name (e.g., jboss, mysql)

        Returns:
            Dict with service status or None if failed
        """
        command = f"systemctl is-active {service_name}"
        result = self.execute_command(target_host, command)

        status = result["stdout"].strip()
        is_running = status == "active"

        return {
            "service": service_name,
            "status": status,
            "is_running": is_running,
            "target_host": target_host
        }


# Global SSH helper instance (lazy initialization)
_ssh_helper: Optional[SSHJumpHost] = None


def get_ssh_helper() -> SSHJumpHost:
    """Get or create global SSH helper instance"""
    global _ssh_helper
    if _ssh_helper is None:
        _ssh_helper = SSHJumpHost()
    return _ssh_helper


# Convenience functions for direct use
def execute_remote_command(target_host: str, command: str, timeout: int = 30) -> Dict[str, Any]:
    """Execute command on remote host through jump hosts"""
    return get_ssh_helper().execute_command(target_host, command, timeout)


def test_ssh_connection(target_host: str) -> bool:
    """Test SSH connectivity to target host"""
    return get_ssh_helper().test_connection(target_host)


def get_remote_disk_usage(target_host: str, partition: str = "/") -> Optional[Dict[str, Any]]:
    """Get disk usage from remote host"""
    return get_ssh_helper().check_disk_usage(target_host, partition)


def get_remote_load_average(target_host: str) -> Optional[Dict[str, float]]:
    """Get load average from remote host"""
    return get_ssh_helper().get_load_average(target_host)


def get_remote_memory_info(target_host: str) -> Optional[Dict[str, Any]]:
    """Get memory info from remote host"""
    return get_ssh_helper().get_memory_info(target_host)
