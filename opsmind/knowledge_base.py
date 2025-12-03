"""
Vector Store Knowledge Base for Confluence Documentation
Enables semantic search across all company documentation
"""
import os
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from atlassian import Confluence

from .utils import logger, load_config


class KnowledgeBase:
    """
    Vector store for company documentation (Confluence)
    Enables semantic search to find relevant docs based on meaning, not just keywords
    """

    def __init__(self, persist_directory: str = "integral_sre/data/knowledge_base"):
        """
        Initialize the knowledge base

        Args:
            persist_directory: Where to store the vector database
        """
        self.persist_directory = persist_directory
        Path(persist_directory).mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )

        # Get or create collection for Confluence docs
        self.collection = self.client.get_or_create_collection(
            name="confluence_docs",
            metadata={"description": "Integral Confluence documentation"}
        )

        # Get or create collection for alerts
        self.alerts_collection = self.client.get_or_create_collection(
            name="alert_history",
            metadata={"description": "Historical alert data for semantic search"}
        )

        # Initialize embedding model (all-MiniLM-L6-v2 is fast and good quality)
        logger.info("Loading embedding model...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("Embedding model loaded")

    def get_confluence_client(self) -> Optional[Confluence]:
        """Get configured Confluence client"""
        url = os.getenv("CONFLUENCE_URL")
        user = os.getenv("CONFLUENCE_USER")
        token = os.getenv("CONFLUENCE_TOKEN")

        if not all([url, user, token]):
            logger.warning("Confluence not configured")
            return None

        try:
            return Confluence(url=url, username=user, password=token, cloud=True)
        except Exception as e:
            logger.error(f"Failed to connect to Confluence: {e}")
            return None

    def sync_from_confluence(
        self,
        spaces: Optional[List[str]] = None,
        max_pages_per_space: int = 5000
    ) -> Dict:
        """
        Sync Confluence documentation into vector store

        Args:
            spaces: List of space keys to sync (None = all accessible)
            max_pages_per_space: Maximum number of pages to sync per space (default: 5000)

        Returns:
            Dictionary with sync statistics
        """
        confluence = self.get_confluence_client()
        if not confluence:
            return {
                "status": "error",
                "error": "Confluence not configured"
            }

        logger.info(f"Starting Confluence sync...")

        # Accessible spaces from config or parameter
        if spaces is None:
            config = load_config()
            spaces = ["CS", "INTEGRALWA", "PLATFORM", "ANALYTICS", "CREDITNET", "PE", "SA"]

        documents = []
        metadatas = []
        ids = []

        synced_count = 0
        error_count = 0
        space_stats = {}

        for space_key in spaces:
            try:
                logger.info(f"Syncing space: {space_key}")
                space_page_count = 0

                # Get all pages from space
                pages = confluence.get_all_pages_from_space(
                    space_key,
                    limit=max_pages_per_space,
                    expand="body.storage,version,space"
                )

                for page in pages:
                    try:
                        page_id = page['id']
                        title = page['title']
                        space_name = page.get('space', {}).get('name', space_key)

                        # Get page content
                        content = page.get('body', {}).get('storage', {}).get('value', '')

                        # Clean HTML (basic)
                        import re
                        content = re.sub(r'<[^>]+>', ' ', content)
                        content = re.sub(r'\s+', ' ', content).strip()

                        if not content:
                            continue

                        # Prepare document
                        full_text = f"Title: {title}\n\nContent: {content}"

                        documents.append(full_text)
                        metadatas.append({
                            "page_id": page_id,
                            "title": title,
                            "space": space_key,
                            "space_name": space_name,
                            "url": f"{os.getenv('CONFLUENCE_URL')}/wiki/spaces/{space_key}/pages/{page_id}",
                            "synced_at": datetime.now().isoformat()
                        })
                        ids.append(f"confluence_{space_key}_{page_id}")

                        synced_count += 1
                        space_page_count += 1

                    except Exception as e:
                        logger.warning(f"Error processing page {page.get('id')}: {e}")
                        error_count += 1
                        continue

                space_stats[space_key] = space_page_count
                logger.info(f"Synced {space_page_count} pages from {space_key}")

            except Exception as e:
                logger.error(f"Error syncing space {space_key}: {e}")
                error_count += 1
                space_stats[space_key] = 0
                continue

        # Add to vector store
        if documents:
            logger.info(f"Adding {len(documents)} documents to vector store...")

            # Generate embeddings
            embeddings = self.embedding_model.encode(documents, show_progress_bar=True)

            # Add to ChromaDB
            self.collection.upsert(
                documents=documents,
                embeddings=embeddings.tolist(),
                metadatas=metadatas,
                ids=ids
            )

            logger.info(f"Sync complete: {synced_count} pages added")

        return {
            "status": "success",
            "synced_count": synced_count,
            "error_count": error_count,
            "spaces": spaces,
            "space_stats": space_stats,
            "timestamp": datetime.now().isoformat()
        }

    def search(
        self,
        query: str,
        n_results: int = 5,
        space: Optional[str] = None
    ) -> List[Dict]:
        """
        Semantic search across documentation

        Args:
            query: Natural language query
            n_results: Number of results to return
            space: Filter by space key (optional)

        Returns:
            List of relevant documents with metadata
        """
        logger.info(f"Searching knowledge base: {query}")

        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0]

        # Build filter
        where = {"space": space} if space else None

        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=where
        )

        # Format results
        formatted_results = []

        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i] if 'distances' in results else None

                formatted_results.append({
                    "content": doc,
                    "title": metadata.get("title"),
                    "space": metadata.get("space"),
                    "space_name": metadata.get("space_name"),
                    "url": metadata.get("url"),
                    "relevance_score": 1 - distance if distance else None
                })

        logger.info(f"Found {len(formatted_results)} results")
        return formatted_results

    def get_relevant_context(
        self,
        query: str,
        n_results: int = 3
    ) -> str:
        """
        Get relevant context from knowledge base for AI prompts

        Args:
            query: Query describing what you need help with
            n_results: Number of docs to include

        Returns:
            Formatted context string to include in AI prompt
        """
        results = self.search(query, n_results=n_results)

        if not results:
            return "No relevant documentation found in knowledge base."

        context_parts = ["# Relevant Documentation from Knowledge Base\n"]

        for i, result in enumerate(results, 1):
            context_parts.append(f"\n## Document {i}: {result['title']}")
            context_parts.append(f"**Source:** {result['space_name']} Space")
            context_parts.append(f"**URL:** {result['url']}")
            context_parts.append(f"\n{result['content'][:500]}...")  # Truncate for context
            context_parts.append("\n---\n")

        return "\n".join(context_parts)

    def get_stats(self) -> Dict:
        """Get knowledge base statistics"""
        count = self.collection.count()

        # Get unique spaces
        all_metadata = self.collection.get()
        spaces = set()
        if all_metadata['metadatas']:
            spaces = {m.get('space') for m in all_metadata['metadatas']}

        return {
            "total_documents": count,
            "spaces_indexed": list(spaces),
            "space_count": len(spaces),
            "storage_path": self.persist_directory
        }

    def clear(self):
        """Clear all documents from knowledge base"""
        logger.warning("Clearing knowledge base...")
        self.client.delete_collection("confluence_docs")
        self.collection = self.client.get_or_create_collection(
            name="confluence_docs",
            metadata={"description": "Integral Confluence documentation"}
        )
        logger.info("Knowledge base cleared")

    def sync_alerts_from_csv(self, csv_path: str = "integral_sre/data/alerts.csv") -> Dict:
        """
        Sync alerts from CSV into vector store for semantic search

        Args:
            csv_path: Path to alerts CSV file

        Returns:
            Dictionary with sync statistics
        """
        import pandas as pd
        import gc

        logger.info(f"Syncing alerts from {csv_path}")

        try:
            # Load alerts
            df = pd.read_csv(csv_path)

            if df.empty:
                del df
                gc.collect()
                return {
                    "status": "success",
                    "synced_count": 0,
                    "error": "No alerts in CSV"
                }

            documents = []
            metadatas = []
            ids = []

            synced_count = 0

            for idx, row in df.iterrows():
                try:
                    # Create semantic-rich alert document
                    alert_text = f"""
Alert Code: {row['code']}
Service: {row['service']}
Region: {row['region']}
Severity: {row['severity']}
Count: {row['count']}
Timestamp: {row['timestamp']}
Description: {row.get('description', 'N/A')}
Message: {row.get('message', 'N/A')}
"""

                    # Create searchable summary
                    summary = f"{row['code']} on {row['service']} in {row['region']}: Sev {row['severity']}, {row['count']} occurrences"

                    documents.append(f"Alert Summary: {summary}\n\n{alert_text}")
                    metadatas.append({
                        "alert_id": f"alert_{idx}",
                        "code": str(row['code']),
                        "service": str(row['service']),
                        "region": str(row['region']),
                        "severity": str(row['severity']),
                        "count": int(row['count']),
                        "timestamp": str(row['timestamp']),
                        "type": "alert"
                    })
                    ids.append(f"alert_{idx}_{row['timestamp']}")

                    synced_count += 1

                except Exception as e:
                    logger.warning(f"Error processing alert row {idx}: {e}")
                    continue

            # Add to vector store
            if documents:
                logger.info(f"Adding {len(documents)} alerts to vector store...")

                # Generate embeddings
                embeddings = self.embedding_model.encode(documents, show_progress_bar=True)

                # Add to ChromaDB
                self.alerts_collection.upsert(
                    documents=documents,
                    embeddings=embeddings.tolist(),
                    metadatas=metadatas,
                    ids=ids
                )

            # Cleanup DataFrame
            del df
            gc.collect()

            logger.info(f"Alert sync complete: {synced_count} alerts added")

            return {
                "status": "success",
                "synced_count": synced_count,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error syncing alerts: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    def search_alerts(
        self,
        query: str,
        n_results: int = 10,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Semantic search across historical alerts

        Args:
            query: Natural language query (e.g., "database connection errors", "high severity alerts in Singapore")
            n_results: Number of results to return
            filters: Optional filters (e.g., {"region": "SG", "severity": "3"})

        Returns:
            List of relevant alerts with metadata
        """
        logger.info(f"Searching alerts: {query}")

        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0]

        # Build filter
        where = filters if filters else None

        # Search
        results = self.alerts_collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=where
        )

        # Format results
        formatted_results = []

        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i] if 'distances' in results else None

                formatted_results.append({
                    "content": doc,
                    "code": metadata.get("code"),
                    "service": metadata.get("service"),
                    "region": metadata.get("region"),
                    "severity": metadata.get("severity"),
                    "count": metadata.get("count"),
                    "timestamp": metadata.get("timestamp"),
                    "relevance_score": 1 - distance if distance else None
                })

        logger.info(f"Found {len(formatted_results)} alert results")
        return formatted_results

    def find_similar_alerts(
        self,
        code: str,
        service: str,
        n_results: int = 5
    ) -> List[Dict]:
        """
        Find alerts similar to a given code/service combination

        Args:
            code: Error code
            service: Service name
            n_results: Number of similar alerts to find

        Returns:
            List of similar alerts
        """
        query = f"Alert code {code} on service {service}"
        return self.search_alerts(query, n_results=n_results)

    def get_alert_stats(self) -> Dict:
        """Get alert vector store statistics"""
        count = self.alerts_collection.count()

        # Get unique values
        all_metadata = self.alerts_collection.get()

        stats = {
            "total_alerts": count,
            "unique_codes": 0,
            "unique_services": 0,
            "unique_regions": 0
        }

        if all_metadata['metadatas']:
            stats["unique_codes"] = len(set(m.get('code') for m in all_metadata['metadatas'] if m.get('code')))
            stats["unique_services"] = len(set(m.get('service') for m in all_metadata['metadatas'] if m.get('service')))
            stats["unique_regions"] = len(set(m.get('region') for m in all_metadata['metadatas'] if m.get('region')))

        return stats

    def sync_from_opsgenie(
        self,
        hours: int = 24,
        query: Optional[str] = None,
        priority: Optional[str] = None
    ) -> Dict:
        """
        Sync alerts and incidents from OpsGenie into vector store

        Args:
            hours: Number of hours to look back (default: 24)
            query: Optional OpsGenie query filter
            priority: Optional priority filter (P1, P2, P3, P4, P5)

        Returns:
            Dictionary with sync statistics
        """
        from .opsgenie_integration import OpsGenieClient

        logger.info(f"Starting OpsGenie sync (last {hours} hours)")

        try:
            opsgenie = OpsGenieClient()

            if not opsgenie.api_key:
                return {
                    "status": "error",
                    "error": "OpsGenie API key not configured. Set OPSGENIE_API_KEY environment variable."
                }

            # Get or create OpsGenie collection
            opsgenie_collection = self.client.get_or_create_collection(
                name="opsgenie_data",
                metadata={"description": "OpsGenie alerts and incidents"}
            )

            documents = []
            metadatas = []
            ids = []
            synced_count = 0

            # Fetch recent alerts
            alerts = opsgenie.get_recent_alerts(hours=hours)

            if query or priority:
                # Fetch with additional filters
                alerts = opsgenie.get_alerts(query=query, priority=priority, limit=100)

            logger.info(f"Retrieved {len(alerts)} alerts from OpsGenie")

            # Process alerts
            for alert in alerts:
                try:
                    alert_id = alert.get("id", "")
                    if not alert_id:
                        continue

                    # Create semantic-rich document
                    alert_doc = f"""
OpsGenie Alert ID: {alert_id}
Message: {alert.get('message', 'N/A')}
Priority: {alert.get('priority', 'P3')}
Status: {alert.get('status', 'unknown')}
Source: {alert.get('source', 'unknown')}
Created At: {alert.get('createdAt', '')}
Updated At: {alert.get('updatedAt', '')}
Owner: {alert.get('owner', 'Unassigned')}
Tags: {', '.join(alert.get('tags', []))}
Description: {alert.get('description', 'N/A')}
Details: {alert.get('details', {})}
"""

                    documents.append(alert_doc.strip())

                    # Prepare metadata
                    metadatas.append({
                        "alert_id": alert_id,
                        "message": alert.get("message", "")[:500],  # Truncate
                        "priority": alert.get("priority", "P3"),
                        "status": alert.get("status", "unknown"),
                        "source": alert.get("source", "unknown"),
                        "created_at": alert.get("createdAt", ""),
                        "updated_at": alert.get("updatedAt", ""),
                        "owner": alert.get("owner", "Unassigned"),
                        "tags": ",".join(alert.get("tags", [])),
                        "synced_at": datetime.now().isoformat(),
                        "type": "alert"
                    })

                    ids.append(f"opsgenie_alert_{alert_id}")
                    synced_count += 1

                except Exception as e:
                    logger.warning(f"Error processing alert {alert.get('id', 'unknown')}: {e}")
                    continue

            # Fetch incidents
            try:
                incidents = opsgenie.get_incidents(limit=50)
                logger.info(f"Retrieved {len(incidents)} incidents from OpsGenie")

                for incident in incidents:
                    try:
                        incident_id = incident.get("id", "")
                        if not incident_id:
                            continue

                        incident_doc = f"""
OpsGenie Incident ID: {incident_id}
Message: {incident.get('message', 'N/A')}
Priority: {incident.get('priority', 'P3')}
Status: {incident.get('status', 'unknown')}
Created At: {incident.get('createdAt', '')}
Updated At: {incident.get('updatedAt', '')}
Responders: {', '.join([r.get('name', '') for r in incident.get('responders', [])])}
Tags: {', '.join(incident.get('tags', []))}
Description: {incident.get('description', 'N/A')}
"""

                        documents.append(incident_doc.strip())

                        metadatas.append({
                            "incident_id": incident_id,
                            "message": incident.get("message", "")[:500],
                            "priority": incident.get("priority", "P3"),
                            "status": incident.get("status", "unknown"),
                            "created_at": incident.get("createdAt", ""),
                            "updated_at": incident.get("updatedAt", ""),
                            "tags": ",".join(incident.get("tags", [])),
                            "synced_at": datetime.now().isoformat(),
                            "type": "incident"
                        })

                        ids.append(f"opsgenie_incident_{incident_id}")
                        synced_count += 1

                    except Exception as e:
                        logger.warning(f"Error processing incident {incident.get('id', 'unknown')}: {e}")
                        continue

            except Exception as e:
                logger.warning(f"Could not fetch incidents: {e}")

            # Add to vector store
            if documents:
                logger.info(f"Adding {len(documents)} OpsGenie items to vector store...")

                # Generate embeddings
                embeddings = self.embedding_model.encode(documents, show_progress_bar=True)

                # Add to ChromaDB
                opsgenie_collection.upsert(
                    documents=documents,
                    embeddings=embeddings.tolist(),
                    metadatas=metadatas,
                    ids=ids
                )

                logger.info(f"OpsGenie sync complete: {synced_count} items added")

            return {
                "status": "success",
                "synced_count": synced_count,
                "alerts_count": len(alerts),
                "incidents_count": len(incidents) if 'incidents' in locals() else 0,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error syncing OpsGenie data: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    def search_opsgenie(
        self,
        query: str,
        n_results: int = 10,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Semantic search across OpsGenie data

        Args:
            query: Natural language query
            n_results: Number of results to return
            filters: Optional filters (e.g., {"priority": "P1", "status": "open"})

        Returns:
            List of relevant OpsGenie items with metadata
        """
        logger.info(f"Searching OpsGenie data: {query}")

        # Get OpsGenie collection
        try:
            opsgenie_collection = self.client.get_collection("opsgenie_data")
        except Exception:
            logger.warning("OpsGenie collection not found. Run sync_from_opsgenie first.")
            return []

        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0]

        # Build filter
        where = filters if filters else None

        # Search
        results = opsgenie_collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=where
        )

        # Format results
        formatted_results = []

        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i] if 'distances' in results else None

                formatted_results.append({
                    "content": doc,
                    "type": metadata.get("type"),
                    "id": metadata.get("alert_id") or metadata.get("incident_id"),
                    "message": metadata.get("message"),
                    "priority": metadata.get("priority"),
                    "status": metadata.get("status"),
                    "source": metadata.get("source"),
                    "created_at": metadata.get("created_at"),
                    "tags": metadata.get("tags"),
                    "relevance_score": 1 - distance if distance else None
                })

        logger.info(f"Found {len(formatted_results)} OpsGenie results")
        return formatted_results

    def sync_monitoring_urls(self) -> Dict:
        """
        Sync monitoring dashboard URLs into vector store for semantic search

        Returns:
            Dictionary with sync statistics
        """
        from .monitoring_urls import MonitoringURLs

        logger.info("Starting monitoring URLs sync")

        try:
            # Get or create monitoring URLs collection
            monitoring_collection = self.client.get_or_create_collection(
                name="monitoring_urls",
                metadata={"description": "Monitoring dashboard URLs across all regions"}
            )

            documents = []
            metadatas = []
            ids = []
            synced_count = 0

            # Get all URLs
            all_urls = MonitoringURLs.get_all_urls()
            operations_tools = MonitoringURLs.get_operations_tools()

            # Process regional monitoring URLs
            for region, services in all_urls.items():
                region_name = services.get("region_name", region)

                for service_key, url in services.items():
                    if service_key == "region_name":
                        continue

                    # Create semantic-rich document
                    service_display = service_key.replace("_", " ").title()

                    doc = f"""
Region: {region} - {region_name}
Service: {service_display}
Service Type: {service_key}
URL: {url}
Purpose: {self._get_service_purpose(service_key)}
Access: Requires VPN connection
Category: Regional Monitoring Dashboard
"""

                    documents.append(doc.strip())

                    metadatas.append({
                        "region": region,
                        "region_name": region_name,
                        "service": service_key,
                        "service_display": service_display,
                        "url": url,
                        "category": "regional_monitoring",
                        "synced_at": datetime.now().isoformat()
                    })

                    ids.append(f"monitoring_{region}_{service_key}")
                    synced_count += 1

            # Process operations tools
            for tool_key, url in operations_tools.items():
                tool_display = tool_key.replace("_", " ").title()

                doc = f"""
Service: {tool_display}
Service Type: {tool_key}
URL: {url}
Purpose: {self._get_operations_tool_purpose(tool_key)}
Access: Requires VPN connection
Category: Operations Tools
Region: Global/Cross-Region
"""

                documents.append(doc.strip())

                metadatas.append({
                    "service": tool_key,
                    "service_display": tool_display,
                    "url": url,
                    "category": "operations_tools",
                    "region": "global",
                    "synced_at": datetime.now().isoformat()
                })

                ids.append(f"monitoring_ops_{tool_key}")
                synced_count += 1

            # Add to vector store
            if documents:
                logger.info(f"Adding {len(documents)} monitoring URLs to vector store...")

                # Generate embeddings
                embeddings = self.embedding_model.encode(documents, show_progress_bar=True)

                # Add to ChromaDB
                monitoring_collection.upsert(
                    documents=documents,
                    embeddings=embeddings.tolist(),
                    metadatas=metadatas,
                    ids=ids
                )

                logger.info(f"Monitoring URLs sync complete: {synced_count} entries added")

            return {
                "status": "success",
                "synced_count": synced_count,
                "regions": len(all_urls),
                "operations_tools": len(operations_tools),
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error syncing monitoring URLs: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    def _get_service_purpose(self, service_key: str) -> str:
        """Get purpose description for a monitoring service"""
        purposes = {
            "prometheus": "Metrics collection and time-series data visualization, alert rules",
            "consul": "Service discovery, health checks, and service mesh configuration",
            "kong_admin": "API gateway administration, routes, services, and upstream configuration",
            "grafana": "Metrics visualization, dashboards, and alerting interface",
            "fxcloudwatch": "FXI Grid monitoring, trading system health and metrics",
            "nagios": "Infrastructure monitoring, host and service checks",
            "jenkins": "CI/CD pipeline, build automation and deployment",
            "konga": "Kong GUI for managing API gateway (Kong 3.5.0)",
            "kong_350_manager": "Kong 3.5.0 native management interface"
        }
        return purposes.get(service_key, f"{service_key.replace('_', ' ').title()} monitoring service")

    def _get_operations_tool_purpose(self, tool_key: str) -> str:
        """Get purpose description for operations tools"""
        purposes = {
            "data_server": "Central operations data portal, access to logs, inventories, and tools",
            "docker_services": "Container services administration URLs across all regions",
            "support_utilities": "Business support tools and utilities",
            "fxlog_viewer": "Centralized log viewer for FX trading applications",
            "app_inventory": "Application and server inventory, deployment details",
            "capacity_metrics": "Capacity planning and metrics information",
            "solarwinds": "Network performance monitoring and management",
            "packet_capture": "Network traffic analysis and packet inspection",
            "wazuh": "Security monitoring, intrusion detection, and compliance"
        }
        return purposes.get(tool_key, f"{tool_key.replace('_', ' ').title()} operations tool")

    def search_monitoring_urls(
        self,
        query: str,
        n_results: int = 10,
        region: Optional[str] = None,
        service_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Semantic search across monitoring URLs

        Args:
            query: Natural language query (e.g., "Prometheus in London", "Grafana dashboards")
            n_results: Number of results to return
            region: Filter by region (NY4, LD4, TY3, SG, UAT, DR)
            service_type: Filter by service type (prometheus, grafana, kong_admin, etc.)

        Returns:
            List of relevant monitoring URLs with metadata
        """
        logger.info(f"Searching monitoring URLs: {query}")

        # Get monitoring URLs collection
        try:
            monitoring_collection = self.client.get_collection("monitoring_urls")
        except Exception:
            logger.warning("Monitoring URLs collection not found. Run sync_monitoring_urls first.")
            return []

        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0]

        # Build filters
        filters = {}
        if region:
            filters["region"] = region.upper()
        if service_type:
            filters["service"] = service_type.lower()

        # Search
        results = monitoring_collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=filters if filters else None
        )

        # Format results
        formatted_results = []

        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i] if 'distances' in results else None

                formatted_results.append({
                    "content": doc,
                    "region": metadata.get("region"),
                    "region_name": metadata.get("region_name"),
                    "service": metadata.get("service"),
                    "service_display": metadata.get("service_display"),
                    "url": metadata.get("url"),
                    "category": metadata.get("category"),
                    "relevance_score": 1 - distance if distance else None
                })

        logger.info(f"Found {len(formatted_results)} monitoring URL results")
        return formatted_results

    def sync_inventory_from_csv(self, inventory_dir: str = "docs/data") -> Dict:
        """
        Sync server and application inventory from CSV files into vector store

        Args:
            inventory_dir: Directory containing inventory CSV files

        Returns:
            Dictionary with sync statistics
        """
        import pandas as pd
        import glob
        import gc
        from pathlib import Path

        logger.info(f"Starting inventory sync from {inventory_dir}")

        try:
            # Get or create inventory collection
            inventory_collection = self.client.get_or_create_collection(
                name="server_inventory",
                metadata={"description": "Server and application inventory across all regions"}
            )

            documents = []
            metadatas = []
            ids = []
            synced_count = 0
            files_processed = 0

            # Find all CSV files in the inventory directory
            csv_files = glob.glob(f"{inventory_dir}/*-apps.csv")

            if not csv_files:
                return {
                    "status": "error",
                    "error": f"No inventory CSV files found in {inventory_dir}"
                }

            logger.info(f"Found {len(csv_files)} inventory files")

            # Process each inventory file
            for csv_file in csv_files:
                filename = Path(csv_file).name
                region = filename.split('-')[0].upper()  # Extract region from filename (e.g., NY-apps.csv -> NY)

                logger.info(f"Processing {filename} (Region: {region})")

                try:
                    # Read CSV without headers - handle variable columns
                    df = pd.read_csv(csv_file, header=None, on_bad_lines='skip')

                    # Ensure we have at least the key columns
                    if len(df.columns) < 9:
                        logger.warning(f"Skipping {filename}: not enough columns")
                        del df
                        gc.collect()
                        continue

                    # Assign column names to first 10 columns
                    # CSV format is inconsistent: environment, hostname, service, [ipv4 OR name], [name OR ipv4], [ipv6 OR ipv4], port, col8, col9, version
                    df.columns = [
                        'environment', 'hostname', 'service', 'col4', 'ip1',
                        'ip2', 'port', 'col8', 'col9'
                    ] + [f'col{i}' for i in range(len(df.columns) - 9)]

                    # Status is in different positions - try col9 first, fallback to col8
                    df['status'] = df['col9'].where(df['col9'].notna(), df['col8'])

                    # Extract IPv4 from either ip1 or ip2 (whichever has 10.10.x.x pattern)
                    import re
                    def extract_ipv4(row):
                        for col in ['ip1', 'ip2']:
                            val = str(row.get(col, ''))
                            if re.match(r'10\.10\.\d+\.\d+', val):
                                return val
                        return ''

                    df['ipv4'] = df.apply(extract_ipv4, axis=1)

                    for idx, row in df.iterrows():
                        try:
                            environment = row['environment']
                            hostname = row['hostname']
                            service = row['service']
                            status = row['status']
                            ipv4 = row.get('ipv4', '')
                            port = row.get('port', '')

                            if pd.isna(hostname) or pd.isna(service):
                                continue

                            # Clean IP address and port (remove if NaN or empty)
                            ipv4_clean = str(ipv4) if ipv4 and not pd.isna(ipv4) and str(ipv4) != 'nan' and str(ipv4) != '' else ''
                            port_clean = str(port) if port and not pd.isna(port) and str(port) != 'nan' and str(port) != '' else ''

                            # Create semantic-rich document
                            doc = f"""
Region: {region}
Environment: {environment}
Hostname: {hostname}
Service/Application: {service}
Status: {status}
Server Type: {self._categorize_server(hostname)}
Service Category: {self._categorize_service(service)}
"""
                            # Add IP/port if available
                            if ipv4_clean:
                                doc += f"IPv4: {ipv4_clean}\n"
                            if port_clean:
                                doc += f"Port: {port_clean}\n"

                            documents.append(doc.strip())

                            metadatas.append({
                                "region": region,
                                "environment": str(environment),
                                "hostname": str(hostname),
                                "service": str(service),
                                "status": str(status),
                                "ipv4": ipv4_clean,
                                "port": port_clean,
                                "server_type": self._categorize_server(hostname),
                                "service_category": self._categorize_service(service),
                                "source_file": filename,
                                "synced_at": datetime.now().isoformat()
                            })

                            ids.append(f"inventory_{region}_{hostname}_{service}_{idx}")
                            synced_count += 1

                        except Exception as e:
                            logger.warning(f"Error processing row {idx} in {filename}: {e}")
                            continue

                    files_processed += 1

                    # Clean up DataFrame after processing
                    del df
                    gc.collect()

                except Exception as e:
                    logger.error(f"Error processing file {filename}: {e}")
                    # Cleanup on error
                    if 'df' in locals():
                        del df
                    gc.collect()
                    continue

            # Add to vector store
            if documents:
                logger.info(f"Adding {len(documents)} inventory entries to vector store...")

                # Generate embeddings in batches
                batch_size = 100
                for i in range(0, len(documents), batch_size):
                    batch_docs = documents[i:i+batch_size]
                    batch_meta = metadatas[i:i+batch_size]
                    batch_ids = ids[i:i+batch_size]

                    embeddings = self.embedding_model.encode(batch_docs, show_progress_bar=True)

                    inventory_collection.upsert(
                        documents=batch_docs,
                        embeddings=embeddings.tolist(),
                        metadatas=batch_meta,
                        ids=batch_ids
                    )

                    logger.info(f"Synced batch {i//batch_size + 1}/{(len(documents)-1)//batch_size + 1}")

                logger.info(f"Inventory sync complete: {synced_count} entries added")

            # Cleanup - del df already done in loop, force gc
            gc.collect()

            return {
                "status": "success",
                "synced_count": synced_count,
                "files_processed": files_processed,
                "total_files": len(csv_files),
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error syncing inventory: {e}")
            # Cleanup on error
            gc.collect()
            return {
                "status": "error",
                "error": str(e)
            }

    def _categorize_server(self, hostname: str) -> str:
        """Categorize server based on hostname pattern"""
        hostname_lower = str(hostname).lower()

        if 'fxidb' in hostname_lower or 'db' in hostname_lower:
            return "database"
        elif 'fxiapp' in hostname_lower or 'app' in hostname_lower:
            return "application_server"
        elif 'fxiadp' in hostname_lower or 'adp' in hostname_lower or 'adapter' in hostname_lower:
            return "adapter"
        elif 'fxiclob' in hostname_lower or 'clob' in hostname_lower:
            return "clob_server"
        elif 'haproxy' in hostname_lower or 'proxy' in hostname_lower or 'lb' in hostname_lower:
            return "load_balancer"
        elif 'backup' in hostname_lower:
            return "backup_server"
        elif 'jenkins' in hostname_lower or 'ci' in hostname_lower:
            return "ci_cd"
        elif 'nagios' in hostname_lower or 'monitoring' in hostname_lower:
            return "monitoring"
        else:
            return "infrastructure"

    def _categorize_service(self, service: str) -> str:
        """Categorize service/application"""
        service_lower = str(service).lower()

        categories = {
            'database': ['mysql', 'postgres', 'mariadb', 'mongodb', 'redis'],
            'web_server': ['apache', 'httpd', 'nginx', 'tomcat'],
            'application': ['jboss', 'wildfly', 'java', 'python'],
            'messaging': ['rabbitmq', 'kafka', 'activemq', 'mq'],
            'ci_cd': ['jenkins', 'gitlab', 'bamboo'],
            'monitoring': ['nagios', 'prometheus', 'grafana', 'zabbix'],
            'container': ['docker', 'kubernetes', 'k8s'],
            'security': ['wazuh', 'ossec', 'fail2ban'],
            'proxy': ['haproxy', 'nginx', 'squid'],
        }

        for category, keywords in categories.items():
            if any(keyword in service_lower for keyword in keywords):
                return category

        return "other"

    def search_inventory(
        self,
        query: str,
        n_results: int = 10,
        region: Optional[str] = None,
        server_type: Optional[str] = None,
        service_category: Optional[str] = None
    ) -> List[Dict]:
        """
        Semantic search across server inventory

        Args:
            query: Natural language query
            n_results: Number of results to return
            region: Filter by region (NY, LD4, TY3, SG, UAT, DR)
            server_type: Filter by server type
            service_category: Filter by service category

        Returns:
            List of relevant inventory items with metadata
        """
        logger.info(f"Searching inventory: {query}")

        # Get inventory collection
        try:
            inventory_collection = self.client.get_collection("server_inventory")
        except Exception:
            logger.warning("Inventory collection not found. Run sync_inventory_from_csv first.")
            return []

        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0]

        # Build filters using $and operator for multiple conditions
        filter_list = []
        if region:
            filter_list.append({"region": region.upper()})
        if server_type:
            filter_list.append({"server_type": server_type})
        if service_category:
            filter_list.append({"service_category": service_category})

        # ChromaDB requires $and for multiple filters
        where_clause = None
        if len(filter_list) == 1:
            where_clause = filter_list[0]
        elif len(filter_list) > 1:
            where_clause = {"$and": filter_list}

        # Search
        results = inventory_collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=where_clause
        )

        # Format results
        formatted_results = []

        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i] if 'distances' in results else None

                formatted_results.append({
                    "content": doc,
                    "region": metadata.get("region"),
                    "environment": metadata.get("environment"),
                    "hostname": metadata.get("hostname"),
                    "service": metadata.get("service"),
                    "status": metadata.get("status"),
                    "server_type": metadata.get("server_type"),
                    "service_category": metadata.get("service_category"),
                    "relevance_score": 1 - distance if distance else None
                })

        logger.info(f"Found {len(formatted_results)} inventory results")
        return formatted_results

    def sync_operations_scripts(
        self,
        script_path: str = "/integral/ops/scripts",
        fallback_path: str = None
    ) -> Dict:
        """
        Scan and index operations scripts into vector store

        Args:
            script_path: Primary path to scripts (SVN working copy on server)
            fallback_path: Fallback path if primary not accessible

        Returns:
            Dictionary with sync statistics
        """
        from .script_scanner import ScriptScanner

        logger.info(f"Starting operations scripts sync from {script_path}")

        try:
            scanner = ScriptScanner(base_path=script_path)

            # Scan for scripts
            if os.path.exists(script_path):
                scripts = scanner.scan_svn_scripts(script_path)
            elif fallback_path and os.path.exists(fallback_path):
                logger.info(f"Using fallback path: {fallback_path}")
                scripts = scanner.scan_directory(fallback_path)
            else:
                return {
                    "status": "error",
                    "error": f"Scripts directory not found: {script_path}"
                }

            if not scripts:
                return {
                    "status": "warning",
                    "message": "No scripts found in directory",
                    "scanned_path": script_path
                }

            # Get or create scripts collection
            scripts_collection = self.client.get_or_create_collection(
                name="operations_scripts",
                metadata={"description": "Operations scripts from /integral/ops/scripts"}
            )

            documents = []
            metadatas = []
            ids = []

            # Process each script
            for script in scripts:
                # Generate semantic document
                doc = scanner.generate_script_document(script)
                documents.append(doc)

                # Prepare metadata
                metadatas.append({
                    "filename": script['filename'],
                    "category": script['category'],
                    "language": script['language'],
                    "path": script['path'],
                    "relative_path": script['relative_path'],
                    "description": script['description'][:500],  # Truncate
                    "size": script['size'],
                    "modified": script['modified'],
                    "synced_at": datetime.now().isoformat()
                })

                # Create unique ID
                ids.append(f"script_{script['category']}_{script['filename']}")

            # Add to vector store in batches
            if documents:
                logger.info(f"Adding {len(documents)} scripts to vector store...")

                batch_size = 50
                synced_count = 0

                for i in range(0, len(documents), batch_size):
                    batch_docs = documents[i:i+batch_size]
                    batch_meta = metadatas[i:i+batch_size]
                    batch_ids = ids[i:i+batch_size]

                    embeddings = self.embedding_model.encode(batch_docs, show_progress_bar=True)

                    scripts_collection.upsert(
                        documents=batch_docs,
                        embeddings=embeddings.tolist(),
                        metadatas=batch_meta,
                        ids=batch_ids
                    )

                    synced_count += len(batch_docs)
                    logger.info(f"Synced batch {i//batch_size + 1}/{(len(documents)-1)//batch_size + 1}")

                logger.info(f"Scripts sync complete: {synced_count} scripts indexed")

            # Group by category for stats
            categories = {}
            for script in scripts:
                cat = script['category']
                categories[cat] = categories.get(cat, 0) + 1

            return {
                "status": "success",
                "synced_count": len(scripts),
                "categories": len(categories),
                "category_breakdown": categories,
                "scan_path": script_path if os.path.exists(script_path) else fallback_path,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error syncing operations scripts: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    def search_operations_scripts(
        self,
        query: str,
        n_results: int = 10,
        category: Optional[str] = None,
        language: Optional[str] = None
    ) -> List[Dict]:
        """
        Semantic search across operations scripts

        Args:
            query: Natural language query (e.g., "database backup scripts", "restart jboss")
            n_results: Number of results to return
            category: Filter by category (deploy, backup, jboss, etc.)
            language: Filter by language (bash, python, etc.)

        Returns:
            List of relevant scripts with metadata
        """
        logger.info(f"Searching operations scripts: {query}")

        # Get scripts collection
        try:
            scripts_collection = self.client.get_collection("operations_scripts")
        except Exception:
            logger.warning("Operations scripts collection not found. Run sync_operations_scripts first.")
            return []

        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0]

        # Build filters
        filter_list = []
        if category:
            filter_list.append({"category": category})
        if language:
            filter_list.append({"language": language})

        where_clause = None
        if len(filter_list) == 1:
            where_clause = filter_list[0]
        elif len(filter_list) > 1:
            where_clause = {"$and": filter_list}

        # Search
        results = scripts_collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=where_clause
        )

        # Format results
        formatted_results = []

        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i] if 'distances' in results else None

                formatted_results.append({
                    "content": doc,
                    "filename": metadata.get("filename"),
                    "category": metadata.get("category"),
                    "language": metadata.get("language"),
                    "path": metadata.get("path"),
                    "relative_path": metadata.get("relative_path"),
                    "description": metadata.get("description"),
                    "size": metadata.get("size"),
                    "modified": metadata.get("modified"),
                    "relevance_score": 1 - distance if distance else None
                })

        logger.info(f"Found {len(formatted_results)} script results")
        return formatted_results


# CLI for testing and management
def main():
    """CLI for knowledge base management"""
    import sys
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.knowledge_base <command>[/red]")
        console.print("\nCommands:")
        console.print("  sync         - Sync Confluence documentation")
        console.print("  search <query> - Search knowledge base")
        console.print("  stats        - Show statistics")
        console.print("  clear        - Clear knowledge base")
        console.print("  sync-alerts  - Sync alerts from CSV to vector store")
        console.print("  search-alerts <query> - Search alerts semantically")
        console.print("  alert-stats  - Show alert vector store statistics")
        return 1

    command = sys.argv[1].lower()
    kb = KnowledgeBase()

    if command == "sync":
        console.print("\n📥 [bold blue]Syncing Confluence Documentation[/bold blue]\n")

        result = kb.sync_from_confluence()

        if result["status"] == "success":
            console.print(Panel(
                f"✅ Sync Complete\n\n"
                f"Documents synced: {result['synced_count']}\n"
                f"Errors: {result['error_count']}\n"
                f"Spaces: {', '.join(result['spaces'])}\n"
                f"Timestamp: {result['timestamp']}",
                title="Sync Results",
                border_style="green"
            ))
        else:
            console.print(f"[red]❌ Sync failed: {result.get('error')}[/red]")
            return 1

    elif command == "search":
        if len(sys.argv) < 3:
            console.print("[red]Usage: python -m integral_sre.knowledge_base search <query>[/red]")
            return 1

        query = " ".join(sys.argv[2:])
        console.print(f"\n🔍 [bold blue]Searching: {query}[/bold blue]\n")

        results = kb.search(query, n_results=5)

        if results:
            for i, result in enumerate(results, 1):
                console.print(Panel(
                    f"**{result['title']}**\n\n"
                    f"Space: {result['space_name']}\n"
                    f"Relevance: {result['relevance_score']:.2%}\n\n"
                    f"{result['content'][:200]}...\n\n"
                    f"[link={result['url']}]View in Confluence[/link]",
                    title=f"Result {i}",
                    border_style="cyan"
                ))
        else:
            console.print("[yellow]No results found[/yellow]")

    elif command == "stats":
        console.print("\n📊 [bold blue]Knowledge Base Statistics[/bold blue]\n")

        stats = kb.get_stats()

        table = Table(title="Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Total Documents", str(stats["total_documents"]))
        table.add_row("Spaces Indexed", str(stats["space_count"]))
        table.add_row("Storage Path", stats["storage_path"])

        console.print(table)

        if stats["spaces_indexed"]:
            console.print("\n📚 Indexed Spaces:")
            for space in stats["spaces_indexed"]:
                console.print(f"  - {space}")

    elif command == "clear":
        console.print("\n⚠️  [bold yellow]Are you sure you want to clear the knowledge base? (y/N)[/bold yellow]")
        response = input().lower()
        if response == 'y':
            kb.clear()
            console.print("[green]✅ Knowledge base cleared[/green]")
        else:
            console.print("[yellow]Cancelled[/yellow]")

    elif command == "sync-alerts":
        console.print("\n📥 [bold blue]Syncing Alerts to Vector Store[/bold blue]\n")

        result = kb.sync_alerts_from_csv()

        if result["status"] == "success":
            msg = f"✅ Alert Sync Complete\n\n" \
                  f"Alerts synced: {result['synced_count']}"
            if 'timestamp' in result:
                msg += f"\nTimestamp: {result['timestamp']}"
            if 'error' in result:
                msg += f"\n⚠️  Warning: {result['error']}"

            console.print(Panel(msg, title="Sync Results", border_style="green"))
        else:
            console.print(f"[red]❌ Sync failed: {result.get('error')}[/red]")
            return 1

    elif command == "search-alerts":
        if len(sys.argv) < 3:
            console.print("[red]Usage: python -m integral_sre.knowledge_base search-alerts <query>[/red]")
            return 1

        query = " ".join(sys.argv[2:])
        console.print(f"\n🔍 [bold blue]Searching Alerts: {query}[/bold blue]\n")

        results = kb.search_alerts(query, n_results=10)

        if results:
            for i, result in enumerate(results, 1):
                console.print(Panel(
                    f"**Code:** {result['code']} | **Service:** {result['service']} | **Region:** {result['region']}\n"
                    f"**Severity:** {result['severity']} | **Count:** {result['count']}\n"
                    f"**Timestamp:** {result['timestamp']}\n"
                    f"**Relevance:** {result['relevance_score']:.2%}\n\n"
                    f"{result['content'][:300]}...",
                    title=f"Alert {i}",
                    border_style="cyan"
                ))
        else:
            console.print("[yellow]No alerts found[/yellow]")

    elif command == "alert-stats":
        console.print("\n📊 [bold blue]Alert Vector Store Statistics[/bold blue]\n")

        stats = kb.get_alert_stats()

        table = Table(title="Alert Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Total Alerts", str(stats["total_alerts"]))
        table.add_row("Unique Codes", str(stats["unique_codes"]))
        table.add_row("Unique Services", str(stats["unique_services"]))
        table.add_row("Unique Regions", str(stats["unique_regions"]))

        console.print(table)

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
