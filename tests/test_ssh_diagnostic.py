#!/usr/bin/env python3
"""
SSH Diagnostic Test
Helps diagnose SSH connectivity issues step-by-step
"""
import sys
import os
import subprocess
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables FIRST
from dotenv import load_dotenv
load_dotenv()

from opsmind.ssh_helper import SSHConfig


def test_network_connectivity():
    """Test basic network connectivity to gateway"""
    print("=" * 100)
    print("[1] TESTING NETWORK CONNECTIVITY")
    print("=" * 100)

    config = SSHConfig.from_env()

    print(f"\nPinging gateway: {config.gateway_host}")
    result = subprocess.run(
        ['ping', '-c', '3', config.gateway_host],
        capture_output=True,
        text=True,
        timeout=15
    )

    if result.returncode == 0:
        print("✅ Gateway is reachable")
        # Extract response time
        for line in result.stdout.split('\n'):
            if 'round-trip' in line or 'rtt' in line:
                print(f"   {line.strip()}")
    else:
        print("❌ Gateway is NOT reachable - check VPN connection")
        return False

    return True


def test_ssh_port():
    """Test if SSH port is open"""
    print("\n" + "=" * 100)
    print("[2] TESTING SSH PORT")
    print("=" * 100)

    config = SSHConfig.from_env()

    print(f"\nTesting TCP connection to {config.gateway_host}:{config.gateway_port}")

    result = subprocess.run(
        ['nc', '-z', '-v', '-w', '5', config.gateway_host, str(config.gateway_port)],
        capture_output=True,
        text=True,
        timeout=10
    )

    output = result.stdout + result.stderr
    if 'succeeded' in output.lower() or 'open' in output.lower():
        print(f"✅ Port {config.gateway_port} is open")
        print(f"   {output.strip()}")
    else:
        print(f"❌ Port {config.gateway_port} appears closed or filtered")
        print(f"   {output.strip()}")
        return False

    return True


def test_ssh_config():
    """Check SSH configuration"""
    print("\n" + "=" * 100)
    print("[3] CHECKING SSH CONFIGURATION")
    print("=" * 100)

    config = SSHConfig.from_env()

    print(f"\nSSH Configuration:")
    print(f"   Gateway Host: {config.gateway_host}")
    print(f"   Gateway Port: {config.gateway_port}")
    print(f"   Gateway User: {config.gateway_user}")
    print(f"   Gateway Password: {'*' * len(config.gateway_password) if config.gateway_password else 'NOT SET'}")
    print(f"   Backup Host: {config.backup_host}")
    print(f"   Backup User: {config.backup_user}")

    if not config.gateway_password:
        print("\n❌ SSH_GATEWAY_PASSWORD not set in .env")
        return False
    else:
        print(f"\n✅ SSH_GATEWAY_PASSWORD is configured ({len(config.gateway_password)} characters)")

    # Check sshpass
    result = subprocess.run(['which', 'sshpass'], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✅ sshpass installed: {result.stdout.strip()}")
    else:
        print("❌ sshpass NOT installed - required for password authentication")
        print("   Install with: brew install esolitos/ipa/sshpass")
        return False

    return True


def test_ssh_auth_methods():
    """Test SSH authentication methods"""
    print("\n" + "=" * 100)
    print("[4] TESTING SSH AUTHENTICATION")
    print("=" * 100)

    config = SSHConfig.from_env()

    # Test 1: Check what auth methods are available
    print(f"\nChecking SSH auth methods on gateway...")
    result = subprocess.run(
        [
            'ssh', '-p', str(config.gateway_port),
            '-o', 'StrictHostKeyChecking=no',
            '-o', 'ConnectTimeout=10',
            f'{config.gateway_user}@{config.gateway_host}'
        ],
        input='\n',
        capture_output=True,
        text=True,
        timeout=15
    )

    output = result.stdout + result.stderr
    print(f"SSH server response:\n{output[:500]}")

    # Test 2: Try with sshpass and the configured password
    print(f"\n\nAttempting password authentication with sshpass...")
    print(f"Command: sshpass -p '***' ssh -p {config.gateway_port} {config.gateway_user}@{config.gateway_host} 'echo test'")

    result = subprocess.run(
        [
            'sshpass', '-p', config.gateway_password,
            'ssh', '-p', str(config.gateway_port),
            '-o', 'KexAlgorithms=+diffie-hellman-group1-sha1',
            '-o', 'HostKeyAlgorithms=+ssh-rsa',
            '-o', 'StrictHostKeyChecking=no',
            '-o', 'ConnectTimeout=10',
            '-o', 'PubkeyAuthentication=no',
            f'{config.gateway_user}@{config.gateway_host}',
            'echo "Authentication successful"'
        ],
        capture_output=True,
        text=True,
        timeout=15
    )

    if result.returncode == 0:
        print("✅ SSH authentication SUCCESSFUL!")
        print(f"   Output: {result.stdout.strip()}")
        return True
    else:
        print("❌ SSH authentication FAILED")
        print(f"   Exit code: {result.returncode}")
        print(f"   Stdout: {result.stdout}")
        print(f"   Stderr: {result.stderr}")

        if "Permission denied" in result.stderr:
            print("\n⚠️  Possible issues:")
            print("   1. Password is incorrect")
            print("   2. User account 'aguileras' doesn't exist or is disabled")
            print("   3. Password authentication is disabled on server")
            print("   4. Account requires SSH key instead of password")

        return False


def suggest_manual_test():
    """Suggest manual SSH test"""
    print("\n" + "=" * 100)
    print("[5] MANUAL SSH TEST SUGGESTION")
    print("=" * 100)

    config = SSHConfig.from_env()

    print(f"\nTry connecting manually to verify credentials:")
    print(f"\n   ssh -p {config.gateway_port} {config.gateway_user}@{config.gateway_host}")
    print(f"\nWhen prompted, enter the password manually.")
    print(f"\nIf manual connection works but sshpass fails, the password might contain")
    print(f"special characters that need escaping.")
    print("\n" + "=" * 100)


def main():
    """Run diagnostic tests"""
    try:
        print("\n")
        print("*" * 100)
        print("SSH CONNECTIVITY DIAGNOSTIC TEST")
        print("*" * 100)

        # Test 1: Network
        if not test_network_connectivity():
            print("\n❌ Network connectivity test failed - check VPN")
            return 1

        # Test 2: SSH port
        if not test_ssh_port():
            print("\n❌ SSH port test failed")
            return 1

        # Test 3: Configuration
        if not test_ssh_config():
            print("\n❌ SSH configuration test failed")
            return 1

        # Test 4: Authentication
        if not test_ssh_auth_methods():
            print("\n❌ SSH authentication test failed")
            suggest_manual_test()
            return 1

        print("\n" + "=" * 100)
        print("✅ ALL DIAGNOSTIC TESTS PASSED - SSH IS WORKING!")
        print("=" * 100)
        print("\nYou can now run: poetry run python tests/test_ssh_e2e.py")
        print("=" * 100)

        return 0

    except Exception as e:
        print(f"\n❌ Diagnostic test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
