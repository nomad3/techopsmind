#!/usr/bin/env python3
"""
End-to-End SSH Connectivity Test
Tests multi-hop SSH access to critical infrastructure through Gateway → Backup → Target
"""
import sys
import os
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables FIRST
from dotenv import load_dotenv
load_dotenv()

from opsmind.knowledge_base import KnowledgeBase
from opsmind.ssh_helper import get_ssh_helper, SSHJumpHost


class SSHConnectivityTest:
    """End-to-end SSH connectivity test suite"""

    def __init__(self):
        self.kb = KnowledgeBase()
        self.ssh = get_ssh_helper()
        self.results = []
        self.test_start_time = None

    def print_header(self):
        """Print test header"""
        print("=" * 100)
        print("INTEGRAL SRE - END-TO-END SSH CONNECTIVITY TEST")
        print("=" * 100)
        print(f"Test Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Gateway: {self.ssh.config.gateway_host}:{self.ssh.config.gateway_port}")
        print(f"Backup Host: {self.ssh.config.backup_host}")
        print(f"SSH User: {self.ssh.config.gateway_user}")
        print("=" * 100)

    def check_prerequisites(self) -> bool:
        """Check if SSH is properly configured"""
        print("\n[PREREQUISITE CHECK]")
        print("-" * 100)

        # Check SSH password
        if not self.ssh.config.gateway_password:
            print("❌ FAILED: SSH_GATEWAY_PASSWORD not set in environment")
            print("   Please configure SSH_GATEWAY_PASSWORD in .env file")
            return False

        print(f"✅ SSH Gateway password: Configured")
        print(f"✅ Gateway host: {self.ssh.config.gateway_host}:{self.ssh.config.gateway_port}")
        print(f"✅ Gateway user: {self.ssh.config.gateway_user}")
        print(f"✅ Backup host: {self.ssh.config.backup_host}")

        # Check sshpass
        import subprocess
        try:
            result = subprocess.run(['which', 'sshpass'], capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✅ sshpass installed: {result.stdout.strip()}")
            else:
                print("❌ WARNING: sshpass not found - SSH may not work")
                print("   Install with: brew install esolitos/ipa/sshpass")
                return False
        except Exception as e:
            print(f"⚠️  Could not check sshpass: {e}")

        print("✅ All prerequisites met")
        return True

    def get_test_servers(self) -> List[Tuple[str, str, str]]:
        """
        Query inventory for critical servers to test

        Returns:
            List of (hostname, service, region) tuples
        """
        print("\n[QUERYING INVENTORY FOR CRITICAL SERVERS]")
        print("-" * 100)

        test_servers = []

        # Test categories
        queries = [
            ("MySQL database servers", "NY", 2),
            ("application servers", "LD4", 2),
            ("backup servers", None, 1),
            ("Jenkins", None, 1),
        ]

        for query, region, limit in queries:
            results = self.kb.search_inventory(query, region=region, n_results=limit)

            if results:
                for result in results:
                    hostname = result['hostname']
                    service = result['service']
                    srv_region = result['region']
                    status = result['status']

                    # Only test RUNNING servers
                    if status == 'RUNNING':
                        test_servers.append((hostname, service, srv_region))
                        print(f"✅ Selected: {hostname:20s} - {service:30s} [{srv_region}]")
                    else:
                        print(f"⚠️  Skipped: {hostname:20s} - Status: {status}")
            else:
                print(f"⚠️  No servers found for query: {query}")

        print(f"\n📊 Total servers selected for testing: {len(test_servers)}")
        return test_servers

    def test_ssh_connectivity(self, hostname: str, service: str, region: str) -> Dict:
        """
        Test SSH connectivity to a single server

        Args:
            hostname: Server hostname
            service: Service running on server
            region: Server region

        Returns:
            Test result dictionary
        """
        result = {
            'hostname': hostname,
            'service': service,
            'region': region,
            'test_time': datetime.now(),
            'success': False,
            'response_time_ms': 0,
            'error': None,
            'command_output': None
        }

        try:
            import time
            start_time = time.time()

            # Execute simple verification command (hostname)
            # This is safe and just verifies we can reach the server
            ssh_result = self.ssh.execute_command(
                target_host=hostname,
                command="hostname",  # Safe command - just returns hostname
                timeout=15
            )

            end_time = time.time()
            result['response_time_ms'] = int((end_time - start_time) * 1000)

            if ssh_result['success']:
                result['success'] = True
                result['command_output'] = ssh_result['stdout'].strip()
            else:
                result['error'] = ssh_result['stderr']

        except Exception as e:
            result['error'] = str(e)

        return result

    def run_connectivity_tests(self, servers: List[Tuple[str, str, str]]):
        """Run connectivity tests on all servers"""
        print("\n[RUNNING SSH CONNECTIVITY TESTS]")
        print("=" * 100)
        print("Testing SSH multi-hop chain: Gateway → Backup → Target")
        print("Verification command: hostname (safe, read-only)")
        print("=" * 100)

        for i, (hostname, service, region) in enumerate(servers, 1):
            print(f"\n[Test {i}/{len(servers)}] Testing: {hostname} ({service}) [{region}]")
            print("-" * 100)

            result = self.test_ssh_connectivity(hostname, service, region)
            self.results.append(result)

            if result['success']:
                print(f"✅ SUCCESS - Connected in {result['response_time_ms']}ms")
                print(f"   Hostname verification: {result['command_output']}")
            else:
                print(f"❌ FAILED - {result['error']}")

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 100)
        print("TEST SUMMARY")
        print("=" * 100)

        total_tests = len(self.results)
        successful = sum(1 for r in self.results if r['success'])
        failed = total_tests - successful
        success_rate = (successful / total_tests * 100) if total_tests > 0 else 0

        print(f"\n📊 Overall Statistics:")
        print(f"   Total Tests:    {total_tests}")
        print(f"   Successful:     {successful} ✅")
        print(f"   Failed:         {failed} ❌")
        print(f"   Success Rate:   {success_rate:.1f}%")

        if successful > 0:
            avg_response_time = sum(r['response_time_ms'] for r in self.results if r['success']) / successful
            min_response_time = min(r['response_time_ms'] for r in self.results if r['success'])
            max_response_time = max(r['response_time_ms'] for r in self.results if r['success'])

            print(f"\n⏱️  Response Times (successful tests):")
            print(f"   Average:        {avg_response_time:.0f}ms")
            print(f"   Fastest:        {min_response_time:.0f}ms")
            print(f"   Slowest:        {max_response_time:.0f}ms")

        # Breakdown by region
        print(f"\n🌍 Results by Region:")
        regions = {}
        for result in self.results:
            region = result['region']
            if region not in regions:
                regions[region] = {'total': 0, 'success': 0}
            regions[region]['total'] += 1
            if result['success']:
                regions[region]['success'] += 1

        for region, stats in sorted(regions.items()):
            rate = (stats['success'] / stats['total'] * 100) if stats['total'] > 0 else 0
            print(f"   {region:5s}: {stats['success']}/{stats['total']} ({rate:.0f}%) {'✅' if rate == 100 else '⚠️'}")

        # Detailed results table
        print(f"\n📋 Detailed Results:")
        print("-" * 100)
        print(f"{'Hostname':<20} {'Service':<25} {'Region':<8} {'Status':<10} {'Time (ms)':<12}")
        print("-" * 100)

        for result in self.results:
            status = "✅ SUCCESS" if result['success'] else "❌ FAILED"
            time_str = f"{result['response_time_ms']}" if result['success'] else "N/A"
            print(f"{result['hostname']:<20} {result['service'][:24]:<25} {result['region']:<8} {status:<10} {time_str:<12}")

        # Failed tests details
        failed_results = [r for r in self.results if not r['success']]
        if failed_results:
            print(f"\n❌ Failed Tests Details:")
            print("-" * 100)
            for result in failed_results:
                print(f"   {result['hostname']} ({result['region']}):")
                print(f"      Error: {result['error']}")

        print("\n" + "=" * 100)

        # Final verdict
        if success_rate == 100:
            print("🎉 ALL TESTS PASSED - SSH connectivity fully operational!")
        elif success_rate >= 80:
            print("⚠️  MOSTLY PASSING - Some connectivity issues detected")
        else:
            print("❌ MANY FAILURES - SSH connectivity has significant issues")

        print("=" * 100)

        return success_rate == 100


def main():
    """Main test execution"""
    test = SSHConnectivityTest()

    try:
        # Print header
        test.print_header()

        # Check prerequisites
        if not test.check_prerequisites():
            print("\n❌ Prerequisite check failed - cannot proceed with tests")
            return 1

        # Get test servers from inventory
        test_servers = test.get_test_servers()

        if not test_servers:
            print("\n❌ No servers found in inventory to test")
            return 1

        # Run connectivity tests
        test.run_connectivity_tests(test_servers)

        # Print summary
        all_passed = test.print_summary()

        return 0 if all_passed else 1

    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
