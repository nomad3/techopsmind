"""
Integral Infrastructure Hostname Parser
Extracted from opsmind/infrastructure.py

Parses Integral-specific hostname conventions:
- ppfxidb1 = Production Primary FX Integral Database 1 (London)
- spfxiclob5 = Singapore FX Integral CLOB 5
- etc.
"""
import re
from typing import Dict, Any, Optional, Tuple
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
    system_type: str
    server_number: Optional[int]
    full_description: str
    is_prod: bool
    is_backup: bool


class IntegralHostnameParser:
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

    def parse(self, hostname: str) -> Dict[str, Any]:
        """
        Parse Integral hostname into components

        Args:
            hostname: Server hostname (e.g., "ppfxidb1", "spfxiclob5")

        Returns:
            Dict with parsed components:
                - environment: Environment name
                - location: Geographic location
                - server_type: Type of server
                - number: Server number
                - full_description: Human-readable description
                - is_prod: Boolean, is production
                - is_backup: Boolean, is backup server

        Example:
            parse("ppfxidb1") → {
                "environment": "PROD",
                "location": "LDN",
                "server_type": "database",
                "number": 1,
                "full_description": "Production Primary FX Integral Database 1 London",
                "is_prod": True,
                "is_backup": False
            }
        """
        hostname_lower = hostname.lower()

        # Extract prefix (first 2 chars)
        prefix = hostname_lower[:2] if len(hostname_lower) >= 2 else ''

        # Determine environment and location
        environment = self.ENVIRONMENT_PREFIXES.get(prefix, Environment.UNKNOWN)
        location = self.LOCATION_PREFIXES.get(prefix, Location.UNKNOWN)

        # Extract system type (letters after prefix, before number)
        system_match = re.search(r'[a-z]+', hostname_lower[2:])
        system_code = system_match.group(0) if system_match else 'unknown'

        # Get system type description
        system_type = self.SYSTEM_TYPES.get(system_code, system_code)

        # Extract server number
        number_match = re.search(r'\d+', hostname_lower)
        server_number = int(number_match.group(0)) if number_match else None

        # Build full description
        full_description = self._build_description(
            environment, location, system_type, server_number, hostname
        )

        # Flags
        is_prod = environment == Environment.PRODUCTION
        is_backup = 'backup' in hostname_lower or prefix == 'ba'

        return {
            "hostname": hostname,
            "environment": environment.value,
            "location": location.value,
            "server_type": self._normalize_server_type(system_code),
            "number": server_number,
            "full_description": full_description,
            "is_prod": is_prod,
            "is_backup": is_backup
        }

    def _build_description(
        self,
        environment: Environment,
        location: Location,
        system_type: str,
        number: Optional[int],
        hostname: str
    ) -> str:
        """Build human-readable description"""
        parts = []

        if environment != Environment.UNKNOWN:
            parts.append(environment.value)

        if location != Location.UNKNOWN:
            parts.append(location.value)

        parts.append(system_type)

        if number:
            parts.append(str(number))

        if not parts:
            return hostname

        return " ".join(parts)

    def _normalize_server_type(self, system_code: str) -> str:
        """Normalize system code to standard server type"""
        mapping = {
            'fxi': 'application_server',
            'adp': 'adapter',
            'db': 'database',
            'app': 'application_server',
            'gw': 'gateway',
            'nagios': 'monitoring',
            'kvmh': 'hypervisor',
            'mth': 'compute',
            'clob': 'clob_server',
            'vs': 'virtual_service',
            'haproxy': 'load_balancer',
            'web': 'web_server',
            'api': 'api_server',
        }
        return mapping.get(system_code, 'infrastructure')
