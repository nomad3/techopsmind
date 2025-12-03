"""
Integral Alert Patterns
Extracted from opsmind/alert_context.py

Provides Integral-specific:
- Error code families (CLB-XX-029, UA-XX-008, etc.)
- High-chatter services (LClobVS1, etc.)
- Noise detection patterns
"""
import yaml
from pathlib import Path
from typing import Dict, Any, List


class IntegralAlertPatterns:
    """
    Integral-specific alert patterns and error codes

    Loads from plugins/integral/data/alerts_context.yaml
    """

    def __init__(self):
        self.patterns: Dict[str, Any] = {}
        self.error_families: Dict[str, Any] = {}
        self.high_chatter_services: List[str] = []
        self.noise_patterns: List[str] = []

    def load_from_file(self, filepath: Path):
        """Load alert patterns from YAML file"""
        with open(filepath) as f:
            data = yaml.safe_load(f)

        self.patterns = data
        self.error_families = data.get('error_families', {})
        self.high_chatter_services = data.get('high_chatter_services', [])
        self.noise_patterns = data.get('noise_patterns', [])

    def get_patterns(self) -> Dict[str, Any]:
        """
        Get all alert patterns

        Returns:
            Dict with:
                - error_families: Known error code patterns
                - high_chatter_services: Services with high alert volume
                - noise_patterns: Patterns to filter as noise
        """
        if not self.patterns:
            # Load default patterns
            default_file = Path(__file__).parent / "data" / "alerts_context.yaml"
            if default_file.exists():
                self.load_from_file(default_file)

        return {
            "error_families": self.error_families,
            "high_chatter_services": self.high_chatter_services,
            "noise_patterns": self.noise_patterns
        }

    def is_high_chatter(self, service: str) -> bool:
        """Check if service is known high-chatter"""
        return service in self.high_chatter_services

    def get_error_family(self, error_code: str) -> Dict[str, Any]:
        """
        Get error family info for an error code

        Args:
            error_code: Error code (e.g., "CLB-XX-029")

        Returns:
            Dict with error family info or empty dict
        """
        # Match exact or pattern
        for family_code, family_info in self.error_families.items():
            if error_code == family_code or error_code.startswith(family_code.split('-')[0]):
                return family_info

        return {}

    def is_noise(self, alert: str) -> bool:
        """
        Check if alert matches noise patterns

        Args:
            alert: Alert message

        Returns:
            True if considered noise
        """
        import re

        for pattern in self.noise_patterns:
            if re.search(pattern, alert, re.IGNORECASE):
                return True

        return False
