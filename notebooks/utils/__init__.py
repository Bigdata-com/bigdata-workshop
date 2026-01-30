"""
Workshop Notebook Utilities

Shared utilities for BigData Agent API workshop notebooks.
"""

from .client import get_client
from .entities import ENTITIES
from .stream import parse_sse_stream, parse_workflow_stream
from .summary import print_research_summary
from .research import execute_research
from .workflows import execute_workflow, execute_map_reduce
from .charts import execute_with_charts

__all__ = [
    # Client
    "get_client",
    # Entities
    "ENTITIES",
    # Stream parsing
    "parse_sse_stream",
    "parse_workflow_stream",
    # Summary
    "print_research_summary",
    # Execution helpers
    "execute_research",
    "execute_workflow",
    "execute_map_reduce",
    "execute_with_charts",
]
