"""
Historical Data Storage and Analytics
Tracks alerts, interactions, shifts, and on-call rotations for analytics and improvement
"""
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
import json
import pandas as pd

from .utils import logger


class HistoricalDataStore:
    """
    Stores historical data for analytics and trend detection.

    Tracks:
    - Alert history
    - User interactions (questions, tools used)
    - Shift schedules and handoffs
    - On-call rotations
    - Incident history
    """

    def __init__(self, db_path: str = "integral_sre/data/historical.db"):
        """Initialize historical data store with SQLite database."""
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Table 1: Alert History
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alert_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                region TEXT NOT NULL,
                service TEXT NOT NULL,
                code TEXT NOT NULL,
                severity INTEGER NOT NULL,
                count INTEGER NOT NULL,
                message TEXT,
                resolved_at DATETIME,
                resolved_by TEXT,
                resolution_notes TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 2: User Interactions (for analytics)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                user_id TEXT,
                shift_id TEXT,
                tool_name TEXT NOT NULL,
                tool_arguments TEXT,
                response_summary TEXT,
                execution_time_ms INTEGER,
                success BOOLEAN NOT NULL,
                error_message TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 3: Shift Schedule
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS shift_schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shift_id TEXT UNIQUE NOT NULL,
                engineer_name TEXT NOT NULL,
                engineer_email TEXT NOT NULL,
                shift_start DATETIME NOT NULL,
                shift_end DATETIME NOT NULL,
                shift_type TEXT NOT NULL,  -- 'day', 'night', 'weekend'
                timezone TEXT DEFAULT 'UTC',
                status TEXT DEFAULT 'scheduled',  -- 'scheduled', 'active', 'completed'
                handoff_notes TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 4: On-Call Rotation
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS oncall_rotation (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rotation_id TEXT UNIQUE NOT NULL,
                engineer_name TEXT NOT NULL,
                engineer_email TEXT NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                escalation_level INTEGER DEFAULT 1,  -- 1=primary, 2=secondary, 3=tertiary
                contact_phone TEXT,
                contact_slack TEXT,
                notes TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 5: Incident Timeline (detailed tracking)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS incident_timeline (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                event_type TEXT NOT NULL,  -- 'created', 'escalated', 'resolved', 'update'
                engineer_name TEXT,
                description TEXT NOT NULL,
                tool_used TEXT,
                knowledge_base_refs TEXT,  -- JSON array of doc URLs consulted
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 6: Handoff Records
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS shift_handoffs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                handoff_id TEXT UNIQUE NOT NULL,
                from_engineer TEXT NOT NULL,
                to_engineer TEXT NOT NULL,
                handoff_time DATETIME NOT NULL,
                summary TEXT NOT NULL,
                open_incidents TEXT,  -- JSON array
                pending_actions TEXT,  -- JSON array
                documentation_updates TEXT,
                ai_generated BOOLEAN DEFAULT FALSE,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Indexes for faster queries
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_alert_timestamp ON alert_history(timestamp)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_alert_service ON alert_history(service)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_interaction_timestamp ON user_interactions(timestamp)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_interaction_tool ON user_interactions(tool_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_shift_start ON shift_schedule(shift_start)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_oncall_dates ON oncall_rotation(start_date, end_date)")

        conn.commit()
        conn.close()
        logger.info(f"Historical database initialized: {self.db_path}")

    # ==================== Alert History ====================

    def log_alert(self, timestamp: datetime, region: str, service: str,
                   code: str, severity: int, count: int, message: str = None):
        """Log alert to historical database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO alert_history
            (timestamp, region, service, code, severity, count, message)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (timestamp, region, service, code, severity, count, message))

        conn.commit()
        conn.close()

    def mark_alert_resolved(self, alert_id: int, resolved_by: str, notes: str):
        """Mark alert as resolved."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE alert_history
            SET resolved_at = ?, resolved_by = ?, resolution_notes = ?
            WHERE id = ?
        """, (datetime.now(), resolved_by, notes, alert_id))

        conn.commit()
        conn.close()

    def get_alert_history(self, days: int = 7, service: str = None) -> pd.DataFrame:
        """Get alert history as DataFrame."""
        conn = sqlite3.connect(self.db_path)

        query = """
            SELECT * FROM alert_history
            WHERE timestamp >= datetime('now', '-{} days')
        """.format(days)

        if service:
            query += f" AND service = '{service}'"

        query += " ORDER BY timestamp DESC"

        df = pd.read_sql_query(query, conn)
        conn.close()

        return df

    # ==================== User Interactions ====================

    def log_interaction(self, tool_name: str, tool_arguments: dict,
                        success: bool, execution_time_ms: int,
                        user_id: str = None, shift_id: str = None,
                        response_summary: str = None, error_message: str = None):
        """Log user interaction with AI assistant."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO user_interactions
            (timestamp, user_id, shift_id, tool_name, tool_arguments,
             response_summary, execution_time_ms, success, error_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now(), user_id, shift_id, tool_name,
            json.dumps(tool_arguments), response_summary,
            execution_time_ms, success, error_message
        ))

        conn.commit()
        conn.close()

        logger.debug(f"Logged interaction: {tool_name} - success={success}")

    def get_interaction_stats(self, days: int = 30) -> Dict:
        """Get interaction statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Most used tools
        cursor.execute("""
            SELECT tool_name, COUNT(*) as count, AVG(execution_time_ms) as avg_time_ms
            FROM user_interactions
            WHERE timestamp >= datetime('now', '-{} days')
            GROUP BY tool_name
            ORDER BY count DESC
        """.format(days))

        most_used_tools = [
            {"tool": row[0], "count": row[1], "avg_time_ms": row[2]}
            for row in cursor.fetchall()
        ]

        # Success rate
        cursor.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN success THEN 1 ELSE 0 END) as successful
            FROM user_interactions
            WHERE timestamp >= datetime('now', '-{} days')
        """.format(days))

        row = cursor.fetchone()
        total, successful = row[0], row[1]
        success_rate = (successful / total * 100) if total > 0 else 0

        # Most active users
        cursor.execute("""
            SELECT user_id, COUNT(*) as count
            FROM user_interactions
            WHERE timestamp >= datetime('now', '-{} days')
              AND user_id IS NOT NULL
            GROUP BY user_id
            ORDER BY count DESC
            LIMIT 10
        """.format(days))

        most_active_users = [
            {"user": row[0], "interactions": row[1]}
            for row in cursor.fetchall()
        ]

        conn.close()

        return {
            "most_used_tools": most_used_tools,
            "success_rate": round(success_rate, 2),
            "total_interactions": total,
            "most_active_users": most_active_users
        }

    # ==================== Shift Schedule ====================

    def create_shift(self, engineer_name: str, engineer_email: str,
                     shift_start: datetime, shift_end: datetime,
                     shift_type: str = "day", timezone: str = "UTC") -> str:
        """Create new shift schedule."""
        shift_id = f"SHIFT-{shift_start.strftime('%Y%m%d%H%M')}-{engineer_name.replace(' ', '')}"

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO shift_schedule
            (shift_id, engineer_name, engineer_email, shift_start, shift_end,
             shift_type, timezone, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'scheduled')
        """, (shift_id, engineer_name, engineer_email, shift_start,
              shift_end, shift_type, timezone))

        conn.commit()
        conn.close()

        logger.info(f"Created shift: {shift_id}")
        return shift_id

    def get_current_shift(self) -> Optional[Dict]:
        """Get currently active shift."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM shift_schedule
            WHERE shift_start <= datetime('now')
              AND shift_end >= datetime('now')
            ORDER BY shift_start DESC
            LIMIT 1
        """)

        row = cursor.fetchone()
        conn.close()

        if row:
            columns = ['id', 'shift_id', 'engineer_name', 'engineer_email',
                      'shift_start', 'shift_end', 'shift_type', 'timezone',
                      'status', 'handoff_notes', 'created_at']
            return dict(zip(columns, row))

        return None

    def update_shift_handoff(self, shift_id: str, handoff_notes: str):
        """Update shift handoff notes."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE shift_schedule
            SET handoff_notes = ?, status = 'completed'
            WHERE shift_id = ?
        """, (handoff_notes, shift_id))

        conn.commit()
        conn.close()

    # ==================== On-Call Rotation ====================

    def add_oncall_rotation(self, engineer_name: str, engineer_email: str,
                            start_date: datetime, end_date: datetime,
                            escalation_level: int = 1,
                            contact_phone: str = None, contact_slack: str = None):
        """Add on-call rotation entry."""
        rotation_id = f"ROT-{start_date.strftime('%Y%m%d')}-{engineer_name.replace(' ', '')}"

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO oncall_rotation
            (rotation_id, engineer_name, engineer_email, start_date, end_date,
             escalation_level, contact_phone, contact_slack)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (rotation_id, engineer_name, engineer_email, start_date, end_date,
              escalation_level, contact_phone, contact_slack))

        conn.commit()
        conn.close()

        logger.info(f"Added on-call rotation: {rotation_id}")
        return rotation_id

    def get_current_oncall(self, escalation_level: int = 1) -> Optional[Dict]:
        """Get current on-call engineer."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM oncall_rotation
            WHERE date('now') BETWEEN start_date AND end_date
              AND escalation_level = ?
            ORDER BY start_date DESC
            LIMIT 1
        """, (escalation_level,))

        row = cursor.fetchone()
        conn.close()

        if row:
            columns = ['id', 'rotation_id', 'engineer_name', 'engineer_email',
                      'start_date', 'end_date', 'escalation_level',
                      'contact_phone', 'contact_slack', 'notes', 'created_at']
            return dict(zip(columns, row))

        return None

    # ==================== Incident Timeline ====================

    def log_incident_event(self, incident_id: str, event_type: str,
                          description: str, engineer_name: str = None,
                          tool_used: str = None, knowledge_base_refs: List[str] = None):
        """Log incident event to timeline."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        kb_refs_json = json.dumps(knowledge_base_refs) if knowledge_base_refs else None

        cursor.execute("""
            INSERT INTO incident_timeline
            (incident_id, timestamp, event_type, engineer_name, description,
             tool_used, knowledge_base_refs)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (incident_id, datetime.now(), event_type, engineer_name,
              description, tool_used, kb_refs_json))

        conn.commit()
        conn.close()

    def get_incident_timeline(self, incident_id: str) -> List[Dict]:
        """Get complete incident timeline."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM incident_timeline
            WHERE incident_id = ?
            ORDER BY timestamp ASC
        """, (incident_id,))

        rows = cursor.fetchall()
        conn.close()

        columns = ['id', 'incident_id', 'timestamp', 'event_type', 'engineer_name',
                  'description', 'tool_used', 'knowledge_base_refs', 'created_at']

        return [dict(zip(columns, row)) for row in rows]

    def get_shift_history(
        self,
        engineer_name: Optional[str] = None,
        start_date: Optional[datetime] = None,
        days: int = 14
    ) -> pd.DataFrame:
        """
        Get shift history.

        Args:
            engineer_name: Filter by engineer (optional)
            start_date: Start date for query (optional)
            days: Number of days back if no start_date (default: 14)

        Returns:
            DataFrame with shift records
        """
        conn = sqlite3.connect(self.db_path)

        query = "SELECT * FROM shift_schedule WHERE 1=1"
        params = []

        if engineer_name:
            query += " AND engineer_name = ?"
            params.append(engineer_name)

        if start_date:
            query += " AND shift_start >= ?"
            params.append(start_date.isoformat())
        else:
            cutoff = datetime.now() - timedelta(days=days)
            query += " AND shift_start >= ?"
            params.append(cutoff.isoformat())

        query += " ORDER BY shift_start DESC"

        df = pd.read_sql_query(query, conn, params=params)
        conn.close()

        return df

    def get_recent_incidents(self, days: int = 30) -> Dict[str, List[Dict]]:
        """
        Get recent incidents with their timelines.

        Args:
            days: Number of days back (default: 30)

        Returns:
            Dictionary mapping incident_id to list of events
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cutoff = datetime.now() - timedelta(days=days)

        cursor.execute("""
            SELECT *
            FROM incident_timeline
            WHERE timestamp >= ?
            ORDER BY incident_id, timestamp ASC
        """, (cutoff.isoformat(),))

        rows = cursor.fetchall()
        conn.close()

        columns = ['id', 'incident_id', 'timestamp', 'event_type', 'engineer_name',
                  'description', 'tool_used', 'knowledge_base_refs', 'created_at']

        incidents = {}
        for row in rows:
            event = dict(zip(columns, row))
            incident_id = event['incident_id']

            if incident_id not in incidents:
                incidents[incident_id] = []

            incidents[incident_id].append(event)

        return incidents

    # ==================== Shift Handoffs ====================

    def create_handoff(self, from_engineer: str, to_engineer: str,
                      summary: str, open_incidents: List[str] = None,
                      pending_actions: List[str] = None,
                      documentation_updates: str = None,
                      ai_generated: bool = False) -> str:
        """Create shift handoff record."""
        handoff_id = f"HANDOFF-{datetime.now().strftime('%Y%m%d%H%M')}"

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO shift_handoffs
            (handoff_id, from_engineer, to_engineer, handoff_time, summary,
             open_incidents, pending_actions, documentation_updates, ai_generated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (handoff_id, from_engineer, to_engineer, datetime.now(), summary,
              json.dumps(open_incidents or []),
              json.dumps(pending_actions or []),
              documentation_updates, ai_generated))

        conn.commit()
        conn.close()

        logger.info(f"Created handoff: {handoff_id}")
        return handoff_id

    def get_handoff_history(self, days: int = 14) -> pd.DataFrame:
        """
        Get shift handoff history.

        Args:
            days: Number of days back (default: 14)

        Returns:
            DataFrame with handoff records
        """
        conn = sqlite3.connect(self.db_path)

        cutoff = datetime.now() - timedelta(days=days)

        df = pd.read_sql_query("""
            SELECT *
            FROM shift_handoffs
            WHERE handoff_time >= ?
            ORDER BY handoff_time DESC
        """, conn, params=(cutoff.isoformat(),))

        conn.close()

        return df

    # ==================== Analytics ====================

    def get_team_analytics(self, days: int = 30) -> Dict:
        """Get comprehensive team analytics."""
        return {
            "interaction_stats": self.get_interaction_stats(days),
            "alert_stats": self._get_alert_stats(days),
            "shift_coverage": self._get_shift_coverage(days),
            "common_issues": self._get_common_issues(days),
            "timestamp": datetime.now().isoformat()
        }

    def _get_alert_stats(self, days: int) -> Dict:
        """Get alert statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) as total_alerts,
                SUM(count) as total_occurrences,
                AVG(severity) as avg_severity,
                COUNT(DISTINCT service) as affected_services
            FROM alert_history
            WHERE timestamp >= datetime('now', '-{} days')
        """.format(days))

        row = cursor.fetchone()
        conn.close()

        return {
            "total_alerts": row[0] or 0,
            "total_occurrences": row[1] or 0,
            "avg_severity": round(row[2], 2) if row[2] else 0,
            "affected_services": row[3] or 0
        }

    def _get_shift_coverage(self, days: int) -> Dict:
        """Get shift coverage statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) as total_shifts,
                COUNT(DISTINCT engineer_name) as unique_engineers,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_shifts
            FROM shift_schedule
            WHERE shift_start >= datetime('now', '-{} days')
        """.format(days))

        row = cursor.fetchone()
        conn.close()

        return {
            "total_shifts": row[0] or 0,
            "unique_engineers": row[1] or 0,
            "completed_shifts": row[2] or 0
        }

    def _get_common_issues(self, days: int) -> List[Dict]:
        """Get most common issues."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT code, service, COUNT(*) as count
            FROM alert_history
            WHERE timestamp >= datetime('now', '-{} days')
            GROUP BY code, service
            ORDER BY count DESC
            LIMIT 10
        """.format(days))

        rows = cursor.fetchall()
        conn.close()

        return [
            {"code": row[0], "service": row[1], "count": row[2]}
            for row in rows
        ]


# CLI for testing and management
def main():
    """CLI for historical data management."""
    import sys
    from rich.console import Console
    from rich.table import Table

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.historical_data <command>[/red]")
        console.print("\nCommands:")
        console.print("  stats <days>     - Show statistics")
        console.print("  oncall           - Show current on-call")
        console.print("  shift            - Show current shift")
        console.print("  analytics <days> - Show team analytics")
        return 1

    command = sys.argv[1].lower()
    store = HistoricalDataStore()

    if command == "stats":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        stats = store.get_interaction_stats(days)

        console.print(f"\n📊 [bold]Interaction Statistics (Last {days} days)[/bold]\n")
        console.print(f"Success Rate: {stats['success_rate']}%")
        console.print(f"Total Interactions: {stats['total_interactions']}\n")

        if stats['most_used_tools']:
            table = Table(title="Most Used Tools")
            table.add_column("Tool", style="cyan")
            table.add_column("Count", style="green")
            table.add_column("Avg Time (ms)", style="yellow")

            for tool in stats['most_used_tools']:
                table.add_row(
                    tool['tool'],
                    str(tool['count']),
                    str(round(tool['avg_time_ms'], 2)) if tool['avg_time_ms'] else 'N/A'
                )

            console.print(table)

    elif command == "oncall":
        oncall = store.get_current_oncall()
        if oncall:
            console.print(f"\n🚨 [bold]Current On-Call[/bold]\n")
            console.print(f"Name: {oncall['engineer_name']}")
            console.print(f"Email: {oncall['engineer_email']}")
            console.print(f"Until: {oncall['end_date']}")
            if oncall['contact_slack']:
                console.print(f"Slack: {oncall['contact_slack']}")
        else:
            console.print("[yellow]No on-call engineer scheduled[/yellow]")

    elif command == "shift":
        shift = store.get_current_shift()
        if shift:
            console.print(f"\n👷 [bold]Current Shift[/bold]\n")
            console.print(f"Engineer: {shift['engineer_name']}")
            console.print(f"Type: {shift['shift_type']}")
            console.print(f"Until: {shift['shift_end']}")
        else:
            console.print("[yellow]No active shift[/yellow]")

    elif command == "analytics":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        analytics = store.get_team_analytics(days)

        console.print(f"\n📈 [bold]Team Analytics (Last {days} days)[/bold]\n")
        console.print(f"Success Rate: {analytics['interaction_stats']['success_rate']}%")
        console.print(f"Total Alerts: {analytics['alert_stats']['total_alerts']}")
        console.print(f"Shifts Completed: {analytics['shift_coverage']['completed_shifts']}")
        console.print(f"Engineers: {analytics['shift_coverage']['unique_engineers']}")

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
