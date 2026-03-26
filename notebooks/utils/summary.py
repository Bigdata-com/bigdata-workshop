"""
Research Summary Display

Utilities for displaying research execution summaries.
"""

from collections import Counter
from typing import Optional


def print_research_summary(result: dict) -> None:
    """
    Print a detailed summary of research execution.
    
    Args:
        result: Result dictionary from execute_research or execute_workflow
                Expected keys: usage, message_types, tool_trajectory, 
                              final_plan, sources
    """
    print("\n" + "=" * 80)
    print("RESEARCH SUMMARY")
    print("=" * 80)
    
    # Token usage
    _print_token_usage(result.get("consumption", {}))
    
    # Message type distribution
    _print_message_distribution(result.get("message_types", []))
    
    # Tool trajectory
    _print_tool_trajectory(result.get("tool_trajectory", []))
    
    # Final plan state
    _print_final_plan(result.get("final_plan"))
    
    # Sources summary
    _print_sources_summary(result.get("sources", []))
    
    print("\n" + "=" * 80)


def _print_token_usage(consumption: dict) -> None:
    """Print token consumption statistics."""
    input_tokens = consumption.get("input_tokens", 0)
    output_tokens = consumption.get("output_tokens", 0)
    cached_tokens = consumption.get("cached_tokens", 0)
    total_tokens = input_tokens + output_tokens

    print(f"\n📊 TOKEN USAGE")
    print(f"   Input:  {input_tokens:,} tokens")
    print(f"   Output: {output_tokens:,} tokens")
    if cached_tokens:
        print(f"   Cached: {cached_tokens:,} tokens")
    print(f"   Total:  {total_tokens:,} tokens")


def _print_message_distribution(message_types: list) -> None:
    """Print message type distribution."""
    if not message_types:
        return
    
    type_counts = Counter(message_types)
    print(f"\n📨 MESSAGE TYPE DISTRIBUTION ({len(message_types)} total)")
    for msg_type, count in type_counts.most_common():
        bar = "█" * min(count, 20)
        print(f"   {msg_type:12} │ {bar} {count}")


def _print_tool_trajectory(tool_trajectory: list) -> None:
    """Print tool execution trajectory."""
    if not tool_trajectory:
        return
    
    print(f"\n🔧 TOOL TRAJECTORY ({len(tool_trajectory)} calls)")
    unique_tools = sorted(set(tool_trajectory))
    print(f"   Unique tools: {', '.join(unique_tools)}")
    print(f"   Execution order:")
    for i, tool in enumerate(tool_trajectory, 1):
        print(f"   {i:2}. {tool}")


def _print_final_plan(final_plan: Optional[dict]) -> None:
    """Print final research plan state."""
    if not final_plan:
        return
    
    title = final_plan.get("title", "Research Plan")
    steps = final_plan.get("steps", [])
    
    status_icons = {
        "NOT_STARTED": "○",
        "IN_PROGRESS": "◐",
        "COMPLETED": "✓",
        "SKIPPED": "⊘",
        "FAILED": "✗"
    }
    
    completed = sum(1 for s in steps if s.get("status") == "COMPLETED")
    print(f"\n📋 FINAL PLAN STATE: {title}")
    print(f"   Progress: {completed}/{len(steps)} steps completed")
    
    for i, step in enumerate(steps, 1):
        status = step.get("status", "NOT_STARTED")
        description = step.get("description", "")
        # Truncate long descriptions
        if len(description) > 50:
            description = description[:50] + "..."
        icon = status_icons.get(status, "○")
        print(f"   {icon} {i}. {description}")


def _print_sources_summary(sources: list) -> None:
    """Print sources summary."""
    if not sources:
        return
    
    source_names = Counter(
        s.get("source_name") for s in sources if s.get("source_name")
    )
    
    print(f"\n📚 SOURCES ({len(sources)} total)")
    for name, count in source_names.most_common(5):
        print(f"   {name}: {count}")
    
    if len(source_names) > 5:
        print(f"   ... and {len(source_names) - 5} more source types")
