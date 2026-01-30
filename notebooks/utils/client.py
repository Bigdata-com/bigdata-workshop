"""
API Client Configuration

Shared HTTP client setup for all workshop notebooks.
"""

from typing import Optional

import httpx

# Hardcoded base URL for the workshop
BASE_URL = "https://agents.bigdata.com"

# Module-level client singleton
_client: Optional[httpx.Client] = None


def get_client(api_key: Optional[str] = None, timeout: float = 300.0) -> httpx.Client:
    """
    Get or create the shared HTTP client singleton.
    
    Args:
        api_key: Your BigData API key (required on first call)
        timeout: Request timeout in seconds (default 5 minutes)
    
    Returns:
        Shared httpx.Client instance
    
    Raises:
        ValueError: If no client exists and no api_key provided
    """
    global _client
    if _client is None:
        if api_key is None:
            raise ValueError(
                "API key required. Call get_client(api_key='your-key') first, "
                "or pass client= to the function."
            )
        _client = httpx.Client(
            base_url=BASE_URL,
            headers={"X-API-Key": api_key},
            timeout=timeout,
        )
    return _client


def close_client() -> None:
    """Close the shared client if it exists."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
