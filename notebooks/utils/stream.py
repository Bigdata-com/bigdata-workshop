"""
SSE Stream Parsing

Utilities for parsing Server-Sent Events from the API.
"""

import json
from typing import Generator


def parse_sse_stream(response) -> Generator[dict, None, None]:
    """
    Parse SSE stream from /v1/research-agent endpoint.
    
    Args:
        response: httpx streaming response
        
    Yields:
        Parsed JSON event dictionaries
    """
    for line in response.iter_lines():
        if not line or not line.startswith("data: "):
            continue
        data = line[6:]  # Remove "data: " prefix
        if data.strip():
            try:
                yield json.loads(data)
            except json.JSONDecodeError:
                continue


def parse_workflow_stream(response) -> Generator[dict, None, None]:
    """
    Parse SSE stream from /v1/workflow/execute endpoint.
    
    Args:
        response: httpx streaming response
        
    Yields:
        Parsed JSON event dictionaries
    """
    for line in response.iter_lines():
        if not line or not line.startswith("data: "):
            continue
        data = line[6:]
        if data.strip():
            try:
                yield json.loads(data)
            except json.JSONDecodeError:
                continue
