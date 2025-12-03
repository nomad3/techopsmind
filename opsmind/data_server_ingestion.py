"""
Operations Data Server Ingestion
Scrapes and ingests data from http://data1.integral.com
Includes: App inventories, capacity data, monitoring URLs, logs metadata
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime
import os
import re
from .utils import logger


class DataServerIngestion:
    """
    Ingest data from Operations Data Server (data1.integral.com)
    """

    def __init__(self, base_url: str = None):
        """
        Initialize Data Server client

        Args:
            base_url: Base URL (defaults to data1.integral.com)
        """
        self.base_url = base_url or os.getenv("DATA_SERVER_URL", "http://data1.integral.com")
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'IntegralSRE/1.0'
        })
        logger.info(f"Data Server client initialized: {self.base_url}")

    def scrape_server_inventory(self, region: str) -> List[Dict]:
        """
        Scrape server hardware inventory page (nyinventory.html, etc.)
        Contains: hostname, IPs, OS, CPU, RAM, Disk

        Args:
            region: Region code (NY, LD4, TY3, SG, UAT, DR)

        Returns:
            List of dicts with server hardware specs
        """
        # Map region codes to inventory page names
        page_map = {
            'NY': 'nyinventory.html',
            'LD4': 'ld4inventory.html',
            'TY3': 'ty3inventory.html',
            'SG': 'sginventory.html',  # Guess - may not exist
            'UAT': 'uatinventory.html',
            'DR': 'drinventory.html',
        }

        page = page_map.get(region)
        if not page:
            logger.error(f"Unknown region: {region}")
            return []

        url = f"{self.base_url}/{page}"
        logger.info(f"Scraping server inventory from {url}")

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Find the table
            table = soup.find('table', {'id': 'myTable'})
            if not table:
                logger.warning(f"Table not found in {url}, trying without ID...")
                table = soup.find('table')

            if not table:
                logger.error(f"No table found in {url}")
                return []

            # Parse table rows
            rows = []
            for tr in table.find_all('tr')[1:]:  # Skip header
                cells = tr.find_all('td')
                if len(cells) >= 11:  # At least Name through RAM
                    name = cells[0].get_text(strip=True)
                    main_ip = cells[1].get_text(strip=True)
                    all_ipv4 = cells[2].get_text(strip=True)
                    all_ipv6 = cells[3].get_text(strip=True)
                    os = cells[4].get_text(strip=True)
                    kernel = cells[5].get_text(strip=True)
                    arch = cells[6].get_text(strip=True)
                    virt = cells[7].get_text(strip=True)
                    cpu_type = cells[8].get_text(strip=True)
                    vcpus = cells[9].get_text(strip=True)
                    ram_gib = cells[10].get_text(strip=True)
                    disk_size = cells[11].get_text(strip=True) if len(cells) > 11 else ''
                    num_ifaces = cells[12].get_text(strip=True) if len(cells) > 12 else ''

                    rows.append({
                        'region': region,
                        'hostname': name,
                        'main_ip': main_ip,
                        'all_ipv4': all_ipv4,
                        'all_ipv6': all_ipv6,
                        'os': os,
                        'kernel': kernel,
                        'arch': arch,
                        'virt': virt,
                        'cpu_type': cpu_type,
                        'vcpus': vcpus,
                        'ram_gib': ram_gib,
                        'disk_size': disk_size,
                        'num_ifaces': num_ifaces,
                    })

            logger.info(f"Scraped {len(rows)} server specs from {region}")
            return rows

        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return []

    def scrape_inventory_page(self, region: str) -> List[Dict]:
        """
        Scrape inventory HTML page for a region

        Args:
            region: Region code (NY, LD4, TY3, SG, UAT, DR)

        Returns:
            List of dicts with server, application, ip, port, state
        """
        # Map region codes to HTML page names
        page_map = {
            'NY': 'nyapps.html',
            'LD4': 'ldnapps.html',
            'TY3': 'ty3apps.html',
            'SG': 'sgapps.html',
            'UAT': 'uatapps.html',
            'DR': 'drapps.html',
        }

        page = page_map.get(region)
        if not page:
            logger.error(f"Unknown region: {region}")
            return []

        url = f"{self.base_url}/{page}"
        logger.info(f"Scraping inventory from {url}")

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Find the table
            table = soup.find('table', {'id': 'myTable'})
            if not table:
                logger.error(f"Table not found in {url}")
                return []

            # Parse table rows
            rows = []
            for tr in table.find_all('tr')[1:]:  # Skip header
                cells = tr.find_all('td')
                if len(cells) >= 9:
                    environment = cells[0].get_text(strip=True)
                    server = cells[1].get_text(strip=True)
                    application = cells[2].get_text(strip=True)
                    virtual_name = cells[3].get_text(strip=True)
                    internal_ip = cells[4].get_text(strip=True)
                    internal_port = cells[5].get_text(strip=True)
                    stunnel_ip = cells[6].get_text(strip=True)
                    stunnel_conf = cells[7].get_text(strip=True)
                    state = cells[8].get_text(strip=True)
                    release_version = cells[9].get_text(strip=True) if len(cells) > 9 else ''

                    rows.append({
                        'region': region,
                        'environment': environment,
                        'hostname': server,
                        'application': application,
                        'virtual_name': virtual_name,
                        'internal_ip': internal_ip,
                        'internal_port': internal_port,
                        'stunnel_ip': stunnel_ip,
                        'state': state,
                        'release_version': release_version,
                    })

            logger.info(f"Scraped {len(rows)} entries from {region}")
            return rows

        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return []

    def ingest_to_vector_store(
        self,
        persist_directory: str = "integral_sre/data/knowledge_base"
    ) -> Dict:
        """
        Ingest all inventory pages into vector store
        Includes both application inventory (apps) and server inventory (hardware specs)

        Args:
            persist_directory: ChromaDB persist directory

        Returns:
            Dict with status, count, regions
        """
        from .knowledge_base import KnowledgeBase

        kb = KnowledgeBase(persist_directory=persist_directory)

        # Get or create collections
        try:
            apps_collection = kb.client.get_or_create_collection(
                name="data_server_apps",
                metadata={"description": "Application inventory from Operations Data Server"}
            )
            servers_collection = kb.client.get_or_create_collection(
                name="data_server_servers",
                metadata={"description": "Server hardware inventory from Operations Data Server"}
            )
        except Exception as e:
            logger.error(f"Error creating collections: {e}")
            return {"status": "error", "error": str(e)}

        regions = ['NY', 'LD4', 'TY3', 'SG', 'UAT', 'DR']
        all_app_entries = []
        all_server_entries = []

        # Scrape all regions - both apps and servers
        for region in regions:
            # Application inventory
            app_entries = self.scrape_inventory_page(region)
            all_app_entries.extend(app_entries)

            # Server hardware inventory
            server_entries = self.scrape_server_inventory(region)
            all_server_entries.extend(server_entries)

        if not all_app_entries and not all_server_entries:
            return {
                "status": "error",
                "error": "No data scraped from any region"
            }

        logger.info(f"Scraped {len(all_app_entries)} apps + {len(all_server_entries)} servers, preparing for vector store...")

        # Process application entries
        app_documents = []
        app_metadatas = []
        app_ids = []

        for i, entry in enumerate(all_app_entries):
            # Skip if no hostname or application
            if not entry.get('hostname') or not entry.get('application'):
                continue

            # Create semantic document
            doc = f"""
Region: {entry['region']}
Environment: {entry['environment']}
Hostname: {entry['hostname']}
Application: {entry['application']}
State: {entry['state']}
"""
            if entry.get('internal_ip'):
                doc += f"Internal IP: {entry['internal_ip']}\n"
            if entry.get('internal_port'):
                doc += f"Internal Port: {entry['internal_port']}\n"
            if entry.get('virtual_name'):
                doc += f"Virtual Name: {entry['virtual_name']}\n"
            if entry.get('stunnel_ip'):
                doc += f"Stunnel IP: {entry['stunnel_ip']}\n"
            if entry.get('release_version'):
                doc += f"Release: {entry['release_version']}\n"

            app_documents.append(doc.strip())

            app_metadatas.append({
                "region": entry['region'],
                "environment": entry['environment'],
                "hostname": entry['hostname'],
                "application": entry['application'],
                "internal_ip": entry.get('internal_ip', ''),
                "internal_port": entry.get('internal_port', ''),
                "stunnel_ip": entry.get('stunnel_ip', ''),
                "state": entry['state'],
                "release_version": entry.get('release_version', ''),
                "source": "data_server_apps",
                "scraped_at": datetime.now().isoformat()
            })

            app_ids.append(f"dataserver_apps_{entry['region']}_{entry['hostname']}_{entry['application']}_{i}")

        # Process server hardware entries
        server_documents = []
        server_metadatas = []
        server_ids = []

        for i, entry in enumerate(all_server_entries):
            if not entry.get('hostname'):
                continue

            # Create semantic document
            doc = f"""
Region: {entry['region']}
Hostname: {entry['hostname']}
Main IP: {entry.get('main_ip', '')}
OS: {entry.get('os', '')}
vCPUs: {entry.get('vcpus', '')}
RAM: {entry.get('ram_gib', '')} GiB
Disk: {entry.get('disk_size', '')}
Architecture: {entry.get('arch', '')}
Virtualization: {entry.get('virt', '')}
"""
            server_documents.append(doc.strip())

            server_metadatas.append({
                "region": entry['region'],
                "hostname": entry['hostname'],
                "main_ip": entry.get('main_ip', ''),
                "all_ipv4": entry.get('all_ipv4', ''),
                "all_ipv6": entry.get('all_ipv6', ''),
                "os": entry.get('os', ''),
                "kernel": entry.get('kernel', ''),
                "arch": entry.get('arch', ''),
                "virt": entry.get('virt', ''),
                "cpu_type": entry.get('cpu_type', ''),
                "vcpus": entry.get('vcpus', ''),
                "ram_gib": entry.get('ram_gib', ''),
                "disk_size": entry.get('disk_size', ''),
                "source": "data_server_hardware",
                "scraped_at": datetime.now().isoformat()
            })

            server_ids.append(f"dataserver_hardware_{entry['region']}_{entry['hostname']}_{i}")

        # Add to vector stores in batches
        batch_size = 100

        # Ingest apps
        if app_documents:
            logger.info(f"Adding {len(app_documents)} application entries...")
            for i in range(0, len(app_documents), batch_size):
                batch_docs = app_documents[i:i+batch_size]
                batch_meta = app_metadatas[i:i+batch_size]
                batch_ids = app_ids[i:i+batch_size]

                embeddings = kb.embedding_model.encode(batch_docs, show_progress_bar=True)

                apps_collection.upsert(
                    documents=batch_docs,
                    embeddings=embeddings.tolist(),
                    metadatas=batch_meta,
                    ids=batch_ids
                )

        # Ingest servers
        if server_documents:
            logger.info(f"Adding {len(server_documents)} server hardware entries...")
            for i in range(0, len(server_documents), batch_size):
                batch_docs = server_documents[i:i+batch_size]
                batch_meta = server_metadatas[i:i+batch_size]
                batch_ids = server_ids[i:i+batch_size]

                embeddings = kb.embedding_model.encode(batch_docs, show_progress_bar=True)

                servers_collection.upsert(
                    documents=batch_docs,
                    embeddings=embeddings.tolist(),
                    metadatas=batch_meta,
                    ids=batch_ids
                )

        logger.info(f"Data Server ingestion complete: {len(app_documents)} apps + {len(server_documents)} servers")

        return {
            "status": "success",
            "apps_ingested": len(app_documents),
            "servers_ingested": len(server_documents),
            "total": len(app_documents) + len(server_documents),
            "regions": regions,
            "timestamp": datetime.now().isoformat()
        }

    def get_ip_to_hostname_map(self, region: str) -> Dict[str, str]:
        """
        Build IP → hostname mapping from scraped data

        Args:
            region: Region code

        Returns:
            Dict mapping internal_ip → hostname
        """
        entries = self.scrape_inventory_page(region)

        ip_map = {}
        for entry in entries:
            ip = entry.get('internal_ip', '').strip()
            hostname = entry.get('hostname', '').strip()
            if ip and hostname:
                ip_map[ip] = hostname

        logger.info(f"Built IP map for {region}: {len(ip_map)} entries")
        return ip_map

    def explore_monitoring_links(self) -> Dict:
        """
        Explore monitoring tool links from main page

        Returns:
            Dict with discovered monitoring URLs
        """
        try:
            response = self.session.get(self.base_url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')

            links = {
                'prometheus': [],
                'grafana': [],
                'consul': [],
                'kong': [],
                'nagios': [],
                'jenkins': [],
                'fxcloudwatch': [],
            }

            for a in soup.find_all('a', href=True):
                href = a['href']
                text = a.get_text(strip=True).lower()

                if 'prometheus' in text or '/graph' in href:
                    links['prometheus'].append(href)
                elif 'grafana' in text or 'grafana' in href:
                    links['grafana'].append(href)
                elif 'consul' in text or '/ui' in href:
                    links['consul'].append(href)
                elif 'kong' in text or 'kong' in href:
                    links['kong'].append(href)
                elif 'nagios' in text:
                    links['nagios'].append(href)
                elif 'jenkins' in text:
                    links['jenkins'].append(href)
                elif 'fxcloudwatch' in text or 'fxcloudwatch' in href:
                    links['fxcloudwatch'].append(href)

            # Remove duplicates
            for key in links:
                links[key] = list(set(links[key]))

            return {
                "status": "success",
                "links": links,
                "total_links": sum(len(v) for v in links.values())
            }

        except Exception as e:
            logger.error(f"Error exploring links: {e}")
            return {"status": "error", "error": str(e)}


def ingest_data_server_inventory(region: Optional[str] = None) -> str:
    """
    Ingest inventory from Operations Data Server

    Args:
        region: Specific region or None for all regions

    Returns:
        Human-readable summary
    """
    ingestion = DataServerIngestion()

    if region:
        # Single region
        entries = ingestion.scrape_inventory_page(region)
        output = [f"Scraped {len(entries)} entries from {region}"]

        # Sample entries
        if entries:
            output.append("\nSample entries:")
            for entry in entries[:5]:
                ip = entry.get('internal_ip', 'N/A')
                output.append(
                    f"  {entry['hostname']:15s} | {entry['application'][:30]:30s} | IP: {ip}"
                )
    else:
        # All regions
        result = ingestion.ingest_to_vector_store()
        output = [
            f"Operations Data Server Ingestion",
            f"Status: {result.get('status')}",
            f"Entries: {result.get('entries_scraped', 0)}",
            f"Regions: {', '.join(result.get('regions', []))}",
        ]

    return "\n".join(output)
