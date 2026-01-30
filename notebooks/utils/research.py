"""
Research Agent Execution

Helper functions for executing research queries with streaming output.
"""

from collections import Counter
from typing import Optional

from .client import get_client
from .stream import parse_sse_stream
from .summary import print_research_summary


def execute_research(
    message: str,
    effort: str = "standard",
    model: str = "base",
    chat_id: Optional[str] = None,
    persistence_mode: str = "disabled",
    tools_configs: Optional[dict] = None,
    research_plan: Optional[dict] = None,
    show_thinking: bool = True,
    show_planning: bool = True,
    show_actions: bool = True,
    show_summary: bool = True,
    client=None,
) -> dict:
    """
    Execute a research query and return structured results.
    
    Args:
        message: The research question
        effort: Research depth - 'lite', 'standard', or 'max-preview'
        model: Model to use - 'base' or 'pro'
        chat_id: Optional chat ID for follow-up queries
        persistence_mode: 'disabled' (15 min retention) or 'enabled' (indefinite)
        tools_configs: Optional filters for search tools
        research_plan: Optional research plan with steps
        show_thinking: Display THINKING messages (default True)
        show_planning: Display PLANNING messages (default True)
        show_actions: Display ACTION messages (default True)
        show_summary: Display summary after completion (default True)
        client: Optional httpx client (uses shared client if not provided)
    
    Returns:
        dict with: answer, sources, grounding, actions, usage, chat_id,
                   message_types, tool_trajectory, final_plan
    """
    if client is None:
        client = get_client()
    
    result = {
        "answer": "",
        "sources": [],
        "grounding": [],
        "actions": [],
        "usage": {},
        "chat_id": None,
        "message_types": [],
        "tool_trajectory": [],
        "final_plan": None,
    }
    
    payload = {
        "message": message,
        "research_effort": effort,
        "model_name": model,
        "persistence_mode": persistence_mode,
    }
    
    if chat_id:
        payload["chat_id"] = chat_id
    if tools_configs:
        payload["tools_configs"] = tools_configs
    if research_plan:
        payload["research_plan"] = research_plan
    
    # Print query header
    print(f"Query: {message}")
    print(f"Effort: {effort} | Model: {model} | Persistence: {persistence_mode}")
    if chat_id:
        print(f"Follow-up to chat: {chat_id}...")
    if tools_configs:
        filter_keys = list(tools_configs.get("search", {}).get("query_filters", {}).keys())
        print(f"Filters applied: {filter_keys}")
    print("=" * 80)
    
    with client.stream("POST", "/v1/research-agent", json=payload) as response:
        response.raise_for_status()
        
        for event in parse_sse_stream(response):
            result["chat_id"] = event.get("chat_id", result["chat_id"])
            msg = event.get("message", {})
            msg_type = msg.get("type")
            
            # Track all message types
            if msg_type:
                result["message_types"].append(msg_type)
            
            if msg_type == "THINKING":
                content = msg.get("content", "")
                if show_thinking:
                    print(f"[THINKING] {content}...")
            
            elif msg_type == "PLANNING":
                plan = msg.get("plan", {})
                result["final_plan"] = plan  # Always update to capture latest
                
                if show_planning:
                    title = plan.get("title", "Research Plan")
                    steps = plan.get("steps", [])
                    print(f"\n[PLANNING] {title}")
                    for i, step in enumerate(steps, 1):
                        status = step.get("status", "NOT_STARTED")
                        description = step.get("description", "")
                        status_icon = {
                            "NOT_STARTED": "○",
                            "IN_PROGRESS": "◐",
                            "COMPLETED": "✓",
                            "SKIPPED": "⊘",
                            "FAILED": "✗"
                        }.get(status, "○")
                        print(f"  {status_icon} Step {i}: {description} [{status}]")
                    print()
            
            elif msg_type == "ACTION":
                tool = msg.get("tool_name")
                result["actions"].append(tool)
                result["tool_trajectory"].append(tool)
                if show_actions:
                    print(f"[ACTION] {tool}")
            
            elif msg_type == "ANSWER":
                content = msg.get("content", "")
                result["answer"] += content
                print(content, end="", flush=True)
            
            elif msg_type == "GROUNDING":
                for ref in msg.get("references", []):
                    source = ref.get("source", {})
                    if source:
                        result["grounding"].append({
                            "start": ref.get("start"),
                            "end": ref.get("end"),
                            "tool_name": ref.get("tool_name"),
                            "source": source,
                        })
                        result["sources"].append({
                            "type": source.get("type"),
                            "headline": source.get("hd"),
                            "timestamp": source.get("ts"),
                            "source_name": source.get("src_name") or source.get("srcName"),
                            "url": source.get("url"),
                        })
            
            elif msg_type == "COMPLETE":
                usage = msg.get("usage", [])
                result["usage"] = {
                    "input_tokens": sum(u.get("input_tokens", 0) for u in usage),
                    "output_tokens": sum(u.get("output_tokens", 0) for u in usage),
                }
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Sources: {len(result['sources'])} | Tools: {len(set(result['actions']))}")
                print(f"Chat ID: {result['chat_id']}")
    
    # Print research summary
    if show_summary:
        print_research_summary(result)
    
    return result
