"""
Utility functions for OpsMind
"""
import os
import yaml
import gc
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger("opsmind")


def get_project_root() -> Path:
    """Get the project root directory"""
    return Path(__file__).parent.parent


def load_config() -> Dict[str, Any]:
    """Load configuration from config.yaml"""
    config_path = get_project_root() / "opsmind" / "config.yaml"

    if not config_path.exists():
        logger.warning(f"Config file not found: {config_path}")
        return {}

    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    # Substitute environment variables
    config = _substitute_env_vars(config)

    return config


def _substitute_env_vars(config: Any) -> Any:
    """Recursively substitute environment variables in config"""
    if isinstance(config, dict):
        return {k: _substitute_env_vars(v) for k, v in config.items()}
    elif isinstance(config, list):
        return [_substitute_env_vars(item) for item in config]
    elif isinstance(config, str) and config.startswith("${") and config.endswith("}"):
        env_var = config[2:-1]
        return os.getenv(env_var, config)
    return config


def get_data_path(filename: str) -> Path:
    """Get path to data file"""
    return get_project_root() / "opsmind" / "data" / filename


def load_prompt_template() -> str:
    """Load the AI prompt template"""
    config = load_config()
    prompt_path = get_project_root() / config.get("gemini", {}).get(
        "prompt_template_path", "ai_prompts/sre_agent.md"
    )

    if not prompt_path.exists():
        logger.warning(f"Prompt template not found: {prompt_path}")
        return "You are an SRE assistant. Analyze the following data:"

    with open(prompt_path, "r") as f:
        return f.read()


def format_slack_message(content: str, title: str = "SRE Digest") -> Dict[str, Any]:
    """Format content as a Slack message payload"""
    return {
        "blocks": [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": title, "emoji": True},
            },
            {"type": "divider"},
            {"type": "section", "text": {"type": "mrkdwn", "text": content}},
        ]
    }


def send_to_slack(content: str, title: str = "SRE Digest") -> bool:
    """Send content to Slack via webhook"""
    import requests

    config = load_config()
    webhook_url = config.get("slack", {}).get("webhook_url")

    if not webhook_url or webhook_url.startswith("${"):
        logger.warning("Slack webhook URL not configured")
        return False

    payload = format_slack_message(content, title)

    try:
        response = requests.post(webhook_url, json=payload)
        response.raise_for_status()
        logger.info("Successfully sent message to Slack")
        return True
    except Exception as e:
        logger.error(f"Failed to send to Slack: {e}")
        return False

def cleanup_dataframe(df):
    """
    Explicitly release DataFrame memory
    
    Args:
        df: Pandas DataFrame to clean up
    """
    if df is not None:
        del df
        gc.collect()


def read_csv_chunked(file_path: str, chunk_size: int = 1000, **kwargs):
    """
    Read large CSV files in chunks to avoid memory buildup
    
    Args:
        file_path: Path to CSV file
        chunk_size: Number of rows per chunk
        **kwargs: Additional arguments passed to pd.read_csv
        
    Returns:
        List of records from CSV
    """
    import pandas as pd
    
    results = []
    try:
        for chunk in pd.read_csv(file_path, chunksize=chunk_size, **kwargs):
            results.extend(chunk.to_dict('records'))
            # Chunk automatically released after iteration
        logger.debug(f"Loaded {len(results)} records from {file_path}")
    except Exception as e:
        logger.error(f"Error reading CSV {file_path}: {e}")
    
    return results
