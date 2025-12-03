from typing import List
from mcp.types import Tool
from .medallion import MedallionArchitecture

def get_datalake_tools(medallion: MedallionArchitecture) -> List[Tool]:
    return [
        Tool(
            name="ingest_datalake_bronze",
            description="""
            Ingest raw data into the Bronze layer of the Datalake.
            Use this to save raw logs, metrics, or event data.
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Source of the data (e.g., 'slack', 'prometheus', 'logs')",
                    },
                    "data": {
                        "type": "object",
                        "description": "Raw data payload",
                    },
                },
                "required": ["source", "data"],
            },
        ),
        Tool(
            name="process_datalake_silver",
            description="""
            Trigger processing of data from Bronze to Silver layer.
            Cleans, normalizes, and enriches raw data.
            """,
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="aggregate_datalake_gold",
            description="""
            Trigger aggregation of data from Silver to Gold layer.
            Calculates business-level metrics and KPIs.
            """,
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="query_datalake_metrics",
            description="""
            Query metrics from the Datalake (Bronze, Silver, or Gold).

            Layers:
            - Bronze: Raw ingested data
            - Silver: Cleaned and normalized data
            - Gold: Aggregated business metrics
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "layer": {
                        "type": "string",
                        "enum": ["bronze", "silver", "gold"],
                        "description": "Datalake layer to query",
                    },
                    "filter_criteria": {
                        "type": "object",
                        "description": "Optional filter criteria",
                    },
                },
                "required": ["layer"],
            },
        ),
    ]
