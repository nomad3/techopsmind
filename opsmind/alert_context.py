"""
Alert Context and Pattern Intelligence
Provides intelligent alert triage using historical pattern analysis
Integrated with SVN infrastructure knowledge for enhanced context
"""
import yaml
from typing import Dict, List, Optional, Any
from pathlib import Path
from .utils import logger
from .infrastructure import (
    HostnameParser,
    InfrastructureContext,
    ScriptCategory,
    ServerInfo
)


class AlertContextManager:
    """
    Manages alert context loaded from alerts_context.yaml
    Provides intelligent lookup and recommendations for alert triage
    """

    def __init__(self, context_file: str = "integral_sre/data/alerts_context.yaml"):
        """
        Initialize alert context manager

        Args:
            context_file: Path to alerts_context.yaml
        """
        self.context_file = Path(context_file)
        self.context = self._load_context()

    def _load_context(self) -> Dict[str, Any]:
        """Load alert context from YAML file"""
        try:
            if not self.context_file.exists():
                logger.warning(f"Alert context file not found: {self.context_file}")
                return {}

            with open(self.context_file, 'r') as f:
                context = yaml.safe_load(f)

            logger.info(f"Loaded alert context with {len(context.get('error_families_detailed', {}))} error families")
            return context

        except Exception as e:
            logger.error(f"Failed to load alert context: {e}")
            return {}

    def get_error_family(self, error_code: str) -> Optional[Dict]:
        """
        Get detailed information about an error code

        Args:
            error_code: Error code (e.g., "CLB-XX-029", "FCC-XX-008")

        Returns:
            Dictionary with error details, behavior, risk, and recommended actions
        """
        error_families = self.context.get('error_families_detailed', {})

        # Direct lookup
        if error_code in error_families:
            return {
                'code': error_code,
                **error_families[error_code]
            }

        # Try case-insensitive lookup
        for code, details in error_families.items():
            if code.upper() == error_code.upper():
                return {
                    'code': code,
                    **details
                }

        return None

    def get_high_chatter_service(self, service_name: str = None, host: str = None) -> Optional[Dict]:
        """
        Get information about high-chatter services (known noisy alerts)

        Args:
            service_name: Service name to lookup
            host: Host name to lookup

        Returns:
            Dictionary with baseline, action threshold, and recommendations
        """
        high_chatter = self.context.get('high_chatter_services', [])

        for service in high_chatter:
            if service_name and service['name'].upper() == service_name.upper():
                return service
            if host and service['host'].upper() == host.upper():
                return service

        return None

    def get_region_insights(self, region: str) -> Optional[Dict]:
        """
        Get region-specific alert patterns and insights

        Args:
            region: Region code (e.g., "PROD-LDN", "PROD-NYC", "PROD-SG", "PROD-TOK")

        Returns:
            Dictionary with dominant alerts, patterns, and tuning ideas
        """
        per_region = self.context.get('per_region', {})

        # Normalize region name
        region_normalized = region.upper().replace('_', '-')
        if not region_normalized.startswith('PROD-'):
            region_normalized = f"PROD-{region_normalized}"

        return per_region.get(region_normalized)

    def get_runbook_pointer(self, service_pattern: str) -> Optional[Dict]:
        """
        Get runbook pointers for common alert scenarios

        Args:
            service_pattern: Service or alert pattern (e.g., "clob_ldn", "ua_grp2_s3_nyc")

        Returns:
            Dictionary with trigger conditions and recommended steps
        """
        runbook_pointers = self.context.get('runbook_pointers', {})

        # Try exact match
        if service_pattern in runbook_pointers:
            return {
                'pattern': service_pattern,
                **runbook_pointers[service_pattern]
            }

        # Try case-insensitive match
        for pattern, details in runbook_pointers.items():
            if pattern.lower() == service_pattern.lower():
                return {
                    'pattern': pattern,
                    **details
                }

        return None

    def is_known_noise(self, error_code: str, service: str, count: int, region: str = None) -> Dict:
        """
        Determine if an alert is known noise based on patterns

        Args:
            error_code: Error code
            service: Service name
            count: Number of occurrences
            region: Region (optional)

        Returns:
            Dictionary with:
            - is_noise: bool
            - confidence: float (0-1)
            - reason: str
            - recommendation: str
        """
        # Check if it's a high-chatter service
        chatter_info = self.get_high_chatter_service(service_name=service)

        if chatter_info:
            baseline = chatter_info.get('baseline', '')
            threshold_str = chatter_info.get('action_threshold', '')

            # Parse baseline (e.g., "10-30 occurrences per 10m")
            if '-' in baseline and 'occurrences' in baseline:
                try:
                    baseline_parts = baseline.split('-')
                    baseline_low = int(baseline_parts[0])
                    baseline_high = int(baseline_parts[1].split()[0])

                    # If count is within baseline, it's likely noise
                    if baseline_low <= count <= baseline_high:
                        return {
                            'is_noise': True,
                            'confidence': 0.85,
                            'reason': f"Alert count ({count}) is within known baseline ({baseline}) for {service}",
                            'recommendation': f"This is expected noise. Action threshold: {threshold_str}",
                            'baseline': baseline,
                            'action_threshold': threshold_str
                        }
                except:
                    pass

        # Check error family patterns
        error_info = self.get_error_family(error_code)

        if error_info:
            risk = error_info.get('risk', '').lower()

            # If marked as "volume spam" or "not user-visible", likely noise
            if 'spam' in risk or 'not necessarily' in risk or 'not user-visible' in risk:
                return {
                    'is_noise': True,
                    'confidence': 0.75,
                    'reason': error_info.get('description', ''),
                    'recommendation': '\n'.join(error_info.get('action', [])),
                    'risk_assessment': error_info.get('risk', '')
                }

        # Not identified as noise
        return {
            'is_noise': False,
            'confidence': 0.5,
            'reason': 'No known noise pattern for this alert',
            'recommendation': 'Investigate as potential real issue'
        }

    def get_triage_recommendation(
        self,
        error_code: str,
        service: str,
        count: int,
        region: str = None,
        consecutive_windows: int = 1
    ) -> Dict:
        """
        Get intelligent triage recommendation for an alert

        Args:
            error_code: Error code
            service: Service name
            count: Number of occurrences
            region: Region
            consecutive_windows: How many consecutive 10m windows this has occurred

        Returns:
            Dictionary with severity, priority, recommended actions, and context
        """
        # Get all relevant context
        error_info = self.get_error_family(error_code)
        chatter_info = self.get_high_chatter_service(service_name=service)
        noise_check = self.is_known_noise(error_code, service, count, region)
        region_insights = self.get_region_insights(region) if region else None

        # Determine severity and priority
        severity = "INFO"
        priority = "P4"
        actions = []
        context_notes = []

        # Analyze based on error family
        if error_info:
            context_notes.append(f"**Error Pattern:** {error_info.get('description', 'N/A')}")

            # Get recommended actions
            if error_info.get('action'):
                actions.extend(error_info['action'])

            # Check behavior patterns
            behavior = error_info.get('behavior', '').lower()
            if 'bursty' in behavior or 'huge counts' in behavior:
                if count > 50:
                    severity = "WARNING"
                    priority = "P3"
                if count > 100:
                    severity = "CRITICAL"
                    priority = "P2"

        # Analyze based on high-chatter service
        if chatter_info:
            threshold_str = chatter_info.get('action_threshold', '')
            context_notes.append(f"**Known Chatter Service:** {chatter_info['name']} ({chatter_info['region']})")
            context_notes.append(f"**Baseline:** {chatter_info['baseline']}")
            context_notes.append(f"**Action Threshold:** {threshold_str}")

            # Parse action threshold to determine severity
            if '>' in threshold_str:
                # Try to extract numeric threshold
                try:
                    threshold_parts = threshold_str.split('>')
                    if len(threshold_parts) > 1:
                        threshold_value = int(threshold_parts[1].split()[0])
                        if count > threshold_value:
                            severity = "WARNING"
                            priority = "P3"
                except:
                    pass

            # Check for consecutive windows
            if 'consecutive' in threshold_str.lower() and consecutive_windows >= 3:
                severity = "WARNING"
                priority = "P3"
                actions.append(f"Alert has occurred for {consecutive_windows} consecutive windows - investigate")

        # Analyze based on noise detection
        if noise_check['is_noise']:
            if severity in ["INFO", "WARNING"]:
                severity = "INFO"
                priority = "P4"
            context_notes.append(f"**Noise Assessment:** {noise_check['reason']} (confidence: {noise_check['confidence']:.0%})")
            if noise_check['recommendation'] != 'Investigate as potential real issue':
                actions.append(noise_check['recommendation'])

        # Region-specific insights
        if region_insights:
            region_pattern = region_insights.get('pattern', [])
            if region_pattern:
                context_notes.append(f"**Region Pattern:** {region_pattern[0] if isinstance(region_pattern, list) else region_pattern}")

        # Default actions if none specified
        if not actions:
            actions = [
                "Check service health and recent deployments",
                "Review service logs for root cause",
                "Monitor for escalation"
            ]

        return {
            'severity': severity,
            'priority': priority,
            'actions': actions,
            'context_notes': context_notes,
            'is_known_noise': noise_check['is_noise'],
            'noise_confidence': noise_check['confidence'],
            'error_details': error_info,
            'chatter_info': chatter_info
        }

    def get_summary_stats(self) -> Dict:
        """Get summary statistics about loaded context"""
        if not self.context:
            return {
                'loaded': False,
                'error': 'No context loaded'
            }

        return {
            'loaded': True,
            'error_families': len(self.context.get('error_families_detailed', {})),
            'high_chatter_services': len(self.context.get('high_chatter_services', [])),
            'regions_covered': len(self.context.get('per_region', {})),
            'runbook_pointers': len(self.context.get('runbook_pointers', {})),
            'total_spaces': len(self.context.get('global_observations', {}).get('1_topology', [])) if self.context.get('global_observations') else 0
        }

    def format_triage_output(self, recommendation: Dict, alert_summary: str = None) -> str:
        """
        Format triage recommendation as markdown for output

        Args:
            recommendation: Triage recommendation dictionary
            alert_summary: Optional alert summary string

        Returns:
            Formatted markdown string
        """
        output = []

        if alert_summary:
            output.append(f"## Alert Summary\n{alert_summary}\n")

        output.append(f"## Triage Assessment\n")
        output.append(f"**Severity:** {recommendation['severity']}")
        output.append(f"**Priority:** {recommendation['priority']}")

        if recommendation['is_known_noise']:
            output.append(f"**⚠️ Known Noise:** Yes (confidence: {recommendation['noise_confidence']:.0%})")
        else:
            output.append(f"**Status:** Requires investigation")

        if recommendation['context_notes']:
            output.append(f"\n### Context\n")
            for note in recommendation['context_notes']:
                output.append(note)

        if recommendation['actions']:
            output.append(f"\n### Recommended Actions\n")
            for i, action in enumerate(recommendation['actions'], 1):
                output.append(f"{i}. {action}")

        if recommendation.get('error_details'):
            error = recommendation['error_details']
            output.append(f"\n### Error Pattern Details\n")
            output.append(f"**Behavior:** {error.get('behavior', 'N/A')}")
            output.append(f"**Risk:** {error.get('risk', 'N/A')}")

        return '\n'.join(output)

    # ============================================================================
    # Infrastructure Integration Methods (SVN Knowledge)
    # ============================================================================

    def get_infrastructure_context(self, service: str = None, hostname: str = None) -> Dict:
        """
        Get infrastructure context for a service or hostname

        Args:
            service: Service name (e.g., "LClobVS1", "UA-GRP2-S3")
            hostname: Server hostname (e.g., "ppfxiadp1", "dmfxidb1")

        Returns:
            Dictionary with server info, affected servers, and environment details
        """
        context = {}

        if hostname:
            # Parse hostname to get environment/location info
            server_info = HostnameParser.parse(hostname)
            context['server'] = {
                'hostname': server_info.hostname,
                'description': server_info.full_description,
                'environment': server_info.environment.value,
                'location': server_info.location.value,
                'system_type': server_info.system_type,
                'is_production': server_info.is_prod,
                'alert_recipients': 'ops-apps@integral.com, clob-alert@integral.com' if server_info.is_prod else 'ops-apps@integral.com'
            }

        if service:
            # Get affected servers for this service
            affected_servers = InfrastructureContext.get_affected_servers(service)
            context['affected_servers'] = affected_servers[:10]  # Limit to 10 for token efficiency
            if len(affected_servers) > 10:
                context['total_affected_servers'] = len(affected_servers)

        return context

    def get_relevant_operations_scripts(self, error_code: str, service: str = None, hostname: str = None) -> List[Dict]:
        """
        Get relevant SVN operations scripts for this alert

        Args:
            error_code: Error code (e.g., "CLB-XX-029")
            service: Service name (optional)
            hostname: Server hostname (optional)

        Returns:
            List of relevant scripts with category, name, and description
        """
        # Determine system type from hostname or service
        system_type = ""
        if hostname:
            server_info = HostnameParser.parse(hostname)
            system_type = server_info.system_type
        elif service:
            # Infer from service name
            if 'Clob' in service or 'CLB' in error_code:
                system_type = 'clob'
            elif 'UA' in error_code or 'adp' in service.lower():
                system_type = 'adp'
            elif 'DB' in service or 'db' in service.lower():
                system_type = 'db'

        # Get relevant scripts from infrastructure
        scripts = InfrastructureContext.get_relevant_scripts(error_code, system_type)

        return scripts

    def enrich_triage_with_infrastructure(
        self,
        error_code: str,
        service: str,
        count: int,
        region: str = None,
        hostname: str = None
    ) -> Dict:
        """
        Enhanced triage that includes infrastructure context

        Args:
            error_code: Error code
            service: Service name
            count: Occurrence count
            region: Region
            hostname: Server hostname (optional)

        Returns:
            Complete triage recommendation with infrastructure context
        """
        # Get base triage recommendation
        base_triage = self.get_triage_recommendation(error_code, service, count, region)

        # Add infrastructure context
        infra_context = self.get_infrastructure_context(service=service, hostname=hostname)
        base_triage['infrastructure'] = infra_context

        # Add relevant operations scripts
        scripts = self.get_relevant_operations_scripts(error_code, service, hostname)
        base_triage['operations_scripts'] = scripts

        # Add environment-specific notes
        if infra_context.get('server'):
            server = infra_context['server']
            if server['is_production']:
                base_triage['actions'].insert(0, f"⚠️  PRODUCTION ALERT ({server['location']}) - Follow change management procedures")

                # Adjust severity for production
                if base_triage['severity'] in ['WARNING', 'HIGH']:
                    base_triage['severity'] = 'HIGH'
                    base_triage['priority'] = 'P1' if count > 100 else 'P2'

        return base_triage

    def format_infrastructure_context(self, infra_context: Dict) -> str:
        """
        Format infrastructure context as markdown

        Args:
            infra_context: Infrastructure context dictionary

        Returns:
            Formatted markdown string
        """
        output = []

        if infra_context.get('server'):
            server = infra_context['server']
            output.append("### Server Information")
            output.append(f"- **Hostname:** {server['hostname']}")
            output.append(f"- **Environment:** {server['environment']} ({server['location']})")
            output.append(f"- **Type:** {server['system_type']}")
            output.append(f"- **Production:** {'Yes ⚠️' if server['is_production'] else 'No'}")
            output.append(f"- **Alert Recipients:** {server['alert_recipients']}")

        if infra_context.get('affected_servers'):
            output.append("\n### Affected Servers")
            servers = infra_context['affected_servers']
            output.append(f"- {', '.join(servers[:5])}")
            if infra_context.get('total_affected_servers', 0) > 5:
                total = infra_context['total_affected_servers']
                output.append(f"- ... and {total - 5} more servers")

        return '\n'.join(output)


# CLI for testing
def main():
    """CLI for alert context management"""
    import sys
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.alert_context <command> [args][/red]")
        console.print("\nCommands:")
        console.print("  stats              - Show context statistics")
        console.print("  error <code>       - Lookup error code details")
        console.print("  service <name>     - Lookup high-chatter service")
        console.print("  region <region>    - Get region insights")
        console.print("  triage <code> <service> <count> [region] - Get triage recommendation")
        return 1

    command = sys.argv[1].lower()
    acm = AlertContextManager()

    if command == "stats":
        stats = acm.get_summary_stats()

        if not stats['loaded']:
            console.print(f"[red]❌ {stats['error']}[/red]")
            return 1

        console.print("\n📊 [bold blue]Alert Context Statistics[/bold blue]\n")

        table = Table(title="Loaded Context")
        table.add_column("Metric", style="cyan")
        table.add_column("Count", style="green")

        table.add_row("Error Families", str(stats['error_families']))
        table.add_row("High-Chatter Services", str(stats['high_chatter_services']))
        table.add_row("Regions Covered", str(stats['regions_covered']))
        table.add_row("Runbook Pointers", str(stats['runbook_pointers']))

        console.print(table)

    elif command == "error":
        if len(sys.argv) < 3:
            console.print("[red]Usage: python -m integral_sre.alert_context error <code>[/red]")
            return 1

        error_code = sys.argv[2]
        info = acm.get_error_family(error_code)

        if info:
            console.print(Panel(
                f"**Description:** {info.get('description', 'N/A')}\n\n"
                f"**Behavior:** {info.get('behavior', 'N/A')}\n\n"
                f"**Risk:** {info.get('risk', 'N/A')}\n\n"
                f"**Recommended Actions:**\n" +
                '\n'.join(f"  {i+1}. {action}" for i, action in enumerate(info.get('action', []))),
                title=f"Error Code: {error_code}",
                border_style="cyan"
            ))
        else:
            console.print(f"[yellow]No information found for error code: {error_code}[/yellow]")

    elif command == "service":
        if len(sys.argv) < 3:
            console.print("[red]Usage: python -m integral_sre.alert_context service <name>[/red]")
            return 1

        service_name = sys.argv[2]
        info = acm.get_high_chatter_service(service_name=service_name)

        if info:
            console.print(Panel(
                f"**Host:** {info.get('host', 'N/A')}\n"
                f"**Region:** {info.get('region', 'N/A')}\n"
                f"**Alert Code:** {info.get('alert_code', 'N/A')}\n\n"
                f"**Baseline:** {info.get('baseline', 'N/A')}\n"
                f"**Action Threshold:** {info.get('action_threshold', 'N/A')}",
                title=f"High-Chatter Service: {service_name}",
                border_style="yellow"
            ))
        else:
            console.print(f"[yellow]No high-chatter service found: {service_name}[/yellow]")

    elif command == "region":
        if len(sys.argv) < 3:
            console.print("[red]Usage: python -m integral_sre.alert_context region <region>[/red]")
            return 1

        region = sys.argv[2]
        info = acm.get_region_insights(region)

        if info:
            console.print(Panel(
                f"**Dominant Alerts:**\n" +
                '\n'.join(f"  - {alert}" for alert in info.get('dominant_alerts', [])) + "\n\n" +
                f"**Pattern:**\n" +
                '\n'.join(f"  - {pattern}" for pattern in info.get('pattern', [])),
                title=f"Region Insights: {region}",
                border_style="green"
            ))
        else:
            console.print(f"[yellow]No insights found for region: {region}[/yellow]")

    elif command == "triage":
        if len(sys.argv) < 5:
            console.print("[red]Usage: python -m integral_sre.alert_context triage <code> <service> <count> [region][/red]")
            return 1

        error_code = sys.argv[2]
        service = sys.argv[3]
        count = int(sys.argv[4])
        region = sys.argv[5] if len(sys.argv) > 5 else None

        recommendation = acm.get_triage_recommendation(error_code, service, count, region)
        formatted = acm.format_triage_output(
            recommendation,
            alert_summary=f"**Code:** {error_code} | **Service:** {service} | **Count:** {count} | **Region:** {region or 'N/A'}"
        )

        console.print(Panel(formatted, title="Triage Recommendation", border_style="blue"))

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
