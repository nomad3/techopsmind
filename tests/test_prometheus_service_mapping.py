#!/usr/bin/env python3
"""
Test mapping between inventory services and Prometheus metrics
"""
import requests
from opsmind.knowledge_base import KnowledgeBase
import os
import re

kb_path = os.path.join(os.getcwd(), 'integral_sre/data/knowledge_base')
kb = KnowledgeBase(persist_directory=kb_path)

# Get Prometheus metrics with server_name label
prom = 'http://prometheus.sg.integral.com'
resp = requests.get(f'{prom}/api/v1/query?query=system_cpu_usage', timeout=10)

prom_data = {}
for r in resp.json()['data']['result']:
    metric = r['metric']
    server_name = metric.get('server_name', '').upper()
    if server_name:
        prom_data[server_name] = {
            'cpu': float(r['value'][1]) * 100,
            'instance': metric.get('instance'),
            'application': metric.get('application'),
            'server_type': metric.get('server_type', metric.get('applicationType', 'unknown'))
        }

print(f'Prometheus has {len(prom_data)} services with metrics')
print('=' * 80)

# Get SG inventory
sg_servers = kb.search_inventory('', region='SG', n_results=200)

# Try to map
print('\nMapping Prometheus services to inventory servers:')
print('=' * 80)

matches = []
for server in sg_servers:
    hostname = server.get('hostname')
    service = server.get('service', '').upper()

    # Check if any Prometheus server_name is in the service field
    for prom_name, prom_metrics in prom_data.items():
        if prom_name in service:
            matches.append({
                'hostname': hostname,
                'service_name': prom_name,
                'cpu': prom_metrics['cpu'],
                'instance': prom_metrics['instance']
            })
            print(f'\n✅ MATCH:')
            print(f'   Server: {hostname}')
            print(f'   Service: {service}')
            print(f'   Prometheus: {prom_name}')
            print(f'   CPU: {prom_metrics["cpu"]:.1f}%')
            print(f'   Instance: {prom_metrics["instance"]}')

print(f'\n\nTotal Matches: {len(matches)} out of {len(sg_servers)} servers')
print(f'Coverage: {len(matches)/len(sg_servers)*100:.1f}%')

if matches:
    print('\n' + '=' * 80)
    print('SUCCESS! We can map Prometheus metrics to servers via service field!')
    print('=' * 80)
