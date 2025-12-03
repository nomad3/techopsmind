"""
Infrastructure Knowledge Module

Provides context about the Integral Operations SVN infrastructure including:
- Hostname parsing and conventions
- Environment detection (PROD, DEMO, UAT, INFRA)
- Server categorization
- Script category mapping
- Operations script discovery
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class Environment(Enum):
    """Infrastructure environments"""
    PRODUCTION = "PROD"
    DEMO = "DEMO"
    UAT = "UAT"
    INFRASTRUCTURE = "INFRA"
    UNKNOWN = "UNKNOWN"


class Location(Enum):
    """Geographic locations"""
    LONDON = "LDN"
    NEW_YORK = "NYC"
    SINGAPORE = "SG"
    TOKYO = "TYO"
    BANGALORE = "BLR"
    PALO_ALTO = "PA"
    MOUNTAIN_VIEW = "MV"
    CUPERTINO = "CU"
    OGG = "OGG"
    UNKNOWN = "UNKNOWN"


@dataclass
class ServerInfo:
    """Parsed server information from hostname"""
    hostname: str
    environment: Environment
    location: Location
    system_type: str  # fxi, adp, db, app, gw, nagios, kvmh, mth
    server_number: Optional[int]
    full_description: str
    is_prod: bool
    is_backup: bool


class HostnameParser:
    """Parse Integral infrastructure hostnames"""

    # Hostname prefix → Location mapping
    LOCATION_PREFIXES = {
        'pp': Location.LONDON,      # Production Primary (London)
        'lp': Location.LONDON,      # London Production
        'tp': Location.TOKYO,       # Tokyo Production
        'sp': Location.SINGAPORE,   # Singapore Production
        'np': Location.NEW_YORK,    # New York Production
        'dm': Location.LONDON,      # Demo (London-based)
        'mv': Location.MOUNTAIN_VIEW,  # Mountain View UAT
        'cu': Location.CUPERTINO,   # Cupertino UAT
        'og': Location.OGG,         # OGG Infrastructure
        'ba': Location.LONDON,      # Backup (London)
    }

    # Hostname prefix → Environment mapping
    ENVIRONMENT_PREFIXES = {
        'pp': Environment.PRODUCTION,
        'lp': Environment.PRODUCTION,
        'tp': Environment.PRODUCTION,
        'sp': Environment.PRODUCTION,
        'np': Environment.PRODUCTION,
        'dm': Environment.DEMO,
        'mv': Environment.UAT,
        'cu': Environment.UAT,
        'og': Environment.INFRASTRUCTURE,
        'ba': Environment.PRODUCTION,  # Backup servers are prod
    }

    # System type descriptions
    SYSTEM_TYPES = {
        'fxi': 'FX Integral Application Server',
        'adp': 'Adapter Server',
        'db': 'Database Server',
        'app': 'Application Server',
        'gw': 'Gateway Server',
        'nagios': 'Nagios Monitoring Server',
        'kvmh': 'KVM Hypervisor',
        'mth': 'Math Server',
        'clob': 'CLOB Server',
        'vs': 'Virtual Service',
        'haproxy': 'HAProxy Load Balancer',
        'web': 'Web Server',
        'api': 'API Server',
    }

    @classmethod
    def parse(cls, hostname: str) -> ServerInfo:
        """
        Parse hostname into structured server information

        Examples:
            ppfxiadp1 → Production FXI Adapter 1 (London)
            dmfxidb1 → Demo FXI Database 1 (London)
            tpfxiapp2 → Production FXI Application 2 (Tokyo)
        """
        hostname = hostname.lower().strip()

        # Extract prefix (first 2 chars)
        prefix = hostname[:2] if len(hostname) >= 2 else ""

        # Determine location and environment
        location = cls.LOCATION_PREFIXES.get(prefix, Location.UNKNOWN)
        environment = cls.ENVIRONMENT_PREFIXES.get(prefix, Environment.UNKNOWN)

        # Extract system type (chars after prefix, before numbers)
        # Pattern: prefix + system_type + number
        match = re.match(r'^([a-z]{2})([a-z]+?)(\d+)?$', hostname)

        system_type = ""
        server_number = None

        if match:
            system_type = match.group(2)
            if match.group(3):
                server_number = int(match.group(3))

        # Build description
        system_desc = cls.SYSTEM_TYPES.get(system_type, f"{system_type.upper()} Server")
        env_name = environment.value if environment != Environment.UNKNOWN else "Unknown Environment"
        loc_name = location.value if location != Location.UNKNOWN else "Unknown Location"

        number_str = f" {server_number}" if server_number else ""
        full_description = f"{env_name} {system_desc}{number_str} ({loc_name})"

        is_prod = environment == Environment.PRODUCTION
        is_backup = prefix == 'ba'

        return ServerInfo(
            hostname=hostname,
            environment=environment,
            location=location,
            system_type=system_type,
            server_number=server_number,
            full_description=full_description,
            is_prod=is_prod,
            is_backup=is_backup
        )


class ScriptCategory:
    """SVN operations script categories"""

    CATEGORIES = {
        # Application Management
        'jboss': {
            'description': 'JBoss application server operations',
            'script_count': 96,
            'examples': ['check-server-caches.sh', 'restart-jboss.sh']
        },
        'fxi': {
            'description': 'FX Integral application-specific scripts',
            'script_count': 373,
            'examples': ['deploy-fxi.sh', 'check-fxi-health.sh']
        },
        'restart': {
            'description': 'Service restart automation',
            'script_count': 81,
            'examples': ['run-restart-service.sh', 'restart-all.sh']
        },
        'sundayrestart': {
            'description': 'Scheduled Sunday restart procedures',
            'script_count': 20,
            'examples': ['restart-component.sh']
        },

        # Infrastructure
        'nagios': {
            'description': 'Nagios monitoring and alerting',
            'script_count': 54,
            'examples': ['run-raise-nagios-alert.sh', 'check-service.sh']
        },
        'zenoss': {
            'description': 'Zenoss monitoring integration',
            'script_count': 15,
            'examples': ['run-raise-zenoss-alert.sh']
        },
        'haproxy': {
            'description': 'HAProxy load balancer management',
            'script_count': 25,
            'examples': ['reload-haproxy.sh', 'check-haproxy-health.sh']
        },
        'network': {
            'description': 'Network device management (Arista switches)',
            'script_count': 30,
            'examples': ['arista_port_migration.py']
        },
        'A10': {
            'description': 'A10 load balancer operations',
            'script_count': 12,
            'examples': ['a10-config.sh']
        },

        # Data & Messaging
        'db': {
            'description': 'Database operations',
            'script_count': 251,
            'examples': ['backup-db.sh', 'restore-db.sh', 'check-db-health.sh']
        },
        'mongodb': {
            'description': 'MongoDB administration',
            'script_count': 24,
            'examples': ['mongodb-backup.sh']
        },
        'mqseries': {
            'description': 'IBM MQ operations',
            'script_count': 27,
            'examples': ['check-mq-queues.sh']
        },
        'rabbitmq': {
            'description': 'RabbitMQ management',
            'script_count': 18,
            'examples': ['rabbitmq-status.sh']
        },

        # Deployment & Maintenance
        'deploy': {
            'description': 'Deployment automation (rsync, SVN, Git)',
            'script_count': 45,
            'examples': ['rsync.sh', 'run-build-svn.sh', 'run-build-git.sh']
        },
        'backup': {
            'description': 'Backup procedures',
            'script_count': 65,
            'examples': ['backup-all.sh', 'backup-config.sh']
        },
        'upgrade': {
            'description': 'Upgrade automation',
            'script_count': 64,
            'examples': ['upgrade-system.sh']
        },
        'audit': {
            'description': 'Audit and compliance scripts',
            'script_count': 150,
            'examples': ['audit-system.sh', 'compliance-check.sh']
        },

        # Monitoring & Reporting
        'capacity': {
            'description': 'Capacity planning and metrics',
            'script_count': 107,
            'examples': ['check-capacity.sh', 'metrics-report.sh']
        },
        'monitor': {
            'description': 'System monitoring',
            'script_count': 40,
            'examples': ['monitor-service.sh']
        },
        'metrics': {
            'description': 'Performance metrics collection',
            'script_count': 35,
            'examples': ['collect-metrics.sh']
        },
        'fxcw': {
            'description': 'FX Connect Workflow metrics',
            'script_count': 41,
            'examples': ['fxcw-metrics.sh']
        },

        # Other
        'security': {
            'description': 'Security operations',
            'script_count': 31,
            'examples': ['security-audit.sh', 'check-vulnerabilities.sh']
        },
        'admin': {
            'description': 'Administrative tasks',
            'script_count': 79,
            'examples': ['user-management.sh', 'system-config.sh']
        },
        'all': {
            'description': 'Shared utilities',
            'script_count': 41,
            'examples': ['util-functions.sh']
        },
        'voip': {
            'description': 'VoIP/Asterisk management',
            'script_count': 31,
            'examples': ['asterisk-config.sh']
        },
        'aws': {
            'description': 'AWS operations',
            'script_count': 32,
            'examples': ['aws-deploy.sh', 'ec2-management.sh']
        },
    }

    @classmethod
    def get_category_info(cls, category: str) -> Optional[Dict]:
        """Get information about a script category"""
        return cls.CATEGORIES.get(category.lower())

    @classmethod
    def list_categories(cls) -> List[str]:
        """List all script categories"""
        return sorted(cls.CATEGORIES.keys())

    @classmethod
    def search_categories(cls, query: str) -> List[Tuple[str, Dict]]:
        """Search for categories matching query"""
        query = query.lower()
        results = []
        for name, info in cls.CATEGORIES.items():
            if (query in name.lower() or
                query in info['description'].lower()):
                results.append((name, info))
        return results


class InfrastructureContext:
    """Provides infrastructure context for alerts and operations"""

    @staticmethod
    def get_affected_servers(service_name: str) -> List[str]:
        """
        Map service name to likely affected servers

        Examples:
            LClobVS1 → [ppfxiclob1, lpfxiclob1, ...]
            UA-GRP2-S3 → [ppfxiadp2, spfxiadp2, ...]
        """
        # Service naming patterns → server patterns
        service_patterns = {
            'LClobVS': ['ppfxiclob', 'lpfxiclob', 'tpfxiclob', 'spfxiclob'],
            'ClbVS': ['ppfxiclob', 'lpfxiclob'],
            'UA-GRP': ['ppfxiadp', 'spfxiadp', 'tpfxiadp'],
            'IOICLOB': ['ppfxiclob', 'lpfxiclob'],
            'FXI': ['ppfxiapp', 'lpfxiapp', 'tpfxiapp', 'spfxiapp'],
        }

        affected = []
        for pattern, server_prefixes in service_patterns.items():
            if pattern in service_name:
                # Generate likely server names
                for prefix in server_prefixes:
                    for num in range(1, 10):  # Assume max 9 servers per type
                        affected.append(f"{prefix}{num}")

        return affected if affected else [f"Unknown servers for {service_name}"]

    @staticmethod
    def get_relevant_scripts(error_code: str, system_type: str) -> List[Dict]:
        """
        Get relevant operations scripts for error code and system type

        Examples:
            CLB-XX-029, clob → [restart scripts, monitoring scripts]
            UA-XX-008, adp → [adapter scripts, network scripts]
        """
        scripts = []

        # Map error families to script categories
        if 'CLB' in error_code or system_type == 'clob':
            scripts.append({
                'category': 'restart',
                'script': 'run-restart-clob.sh',
                'description': 'Restart CLOB services'
            })
            scripts.append({
                'category': 'jboss',
                'script': 'check-server-caches.sh',
                'description': 'Check JBoss server caches'
            })

        if 'UA' in error_code or system_type == 'adp':
            scripts.append({
                'category': 'fxi',
                'script': 'check-fxi-adapter-health.sh',
                'description': 'Check FXI adapter health'
            })
            scripts.append({
                'category': 'restart',
                'script': 'run-restart-adapter.sh',
                'description': 'Restart adapter services'
            })

        if 'DB' in error_code or system_type == 'db':
            scripts.append({
                'category': 'db',
                'script': 'check-db-health.sh',
                'description': 'Check database health'
            })
            scripts.append({
                'category': 'db',
                'script': 'backup-db.sh',
                'description': 'Backup database before changes'
            })

        # Always include monitoring scripts
        scripts.append({
            'category': 'nagios',
            'script': 'run-raise-nagios-alert.sh',
            'description': 'Raise Nagios alert'
        })
        scripts.append({
            'category': 'monitor',
            'script': 'monitor-service.sh',
            'description': 'Monitor service status'
        })

        return scripts

    @staticmethod
    def get_environment_info(hostname: str) -> Dict:
        """Get complete environment information for a hostname"""
        server_info = HostnameParser.parse(hostname)

        return {
            'hostname': server_info.hostname,
            'description': server_info.full_description,
            'environment': server_info.environment.value,
            'location': server_info.location.value,
            'system_type': server_info.system_type,
            'server_number': server_info.server_number,
            'is_production': server_info.is_prod,
            'is_backup': server_info.is_backup,
            'alert_recipients': 'ops-apps@integral.com, clob-alert@integral.com' if server_info.is_prod else 'ops-apps@integral.com',
            'standard_paths': {
                'logs': '/integral/logs/',
                'tmp': '/integral/tmp/',
                'scripts': '/integral/ops/scripts/',
                'config': '/integral/config/'
            }
        }


# CLI for testing
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m integral_sre.infrastructure <command> [args]")
        print("\nCommands:")
        print("  parse <hostname>           - Parse hostname")
        print("  categories                 - List script categories")
        print("  search <query>             - Search script categories")
        print("  servers <service>          - Get affected servers")
        print("  scripts <error> <system>   - Get relevant scripts")
        print("  env <hostname>             - Get environment info")
        sys.exit(1)

    command = sys.argv[1]

    if command == "parse":
        hostname = sys.argv[2]
        info = HostnameParser.parse(hostname)
        print(f"\nHostname: {info.hostname}")
        print(f"Description: {info.full_description}")
        print(f"Environment: {info.environment.value}")
        print(f"Location: {info.location.value}")
        print(f"System Type: {info.system_type}")
        print(f"Server Number: {info.server_number}")
        print(f"Is Production: {info.is_prod}")
        print(f"Is Backup: {info.is_backup}")

    elif command == "categories":
        print("\nScript Categories:")
        for cat in ScriptCategory.list_categories():
            info = ScriptCategory.get_category_info(cat)
            print(f"  {cat:15} - {info['description']} ({info['script_count']} scripts)")

    elif command == "search":
        query = sys.argv[2]
        results = ScriptCategory.search_categories(query)
        print(f"\nSearch results for '{query}':")
        for name, info in results:
            print(f"  {name:15} - {info['description']}")

    elif command == "servers":
        service = sys.argv[2]
        servers = InfrastructureContext.get_affected_servers(service)
        print(f"\nAffected servers for {service}:")
        for server in servers:
            print(f"  {server}")

    elif command == "scripts":
        error = sys.argv[2]
        system = sys.argv[3] if len(sys.argv) > 3 else ""
        scripts = InfrastructureContext.get_relevant_scripts(error, system)
        print(f"\nRelevant scripts for {error} ({system}):")
        for script in scripts:
            print(f"  [{script['category']}] {script['script']} - {script['description']}")

    elif command == "env":
        hostname = sys.argv[2]
        env_info = InfrastructureContext.get_environment_info(hostname)
        print(f"\nEnvironment Info for {hostname}:")
        for key, value in env_info.items():
            print(f"  {key}: {value}")
