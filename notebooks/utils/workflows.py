"""
Workflow Execution

Helper functions for executing workflow templates with streaming output.
"""

from typing import Optional

from .client import get_client
from .stream import parse_workflow_stream
from .summary import print_research_summary


def execute_workflow(
    template: str | dict,
    input_values: Optional[dict] = None,
    time_range: Optional[str] = None,
    model: str = "base",
    reducer_config: Optional[dict] = None,
    show_thinking: bool = True,
    show_planning: bool = True,
    show_actions: bool = True,
    show_summary: bool = True,
    client=None,
) -> dict:
    """
    Execute a workflow template and return structured results.
    
    Args:
        template: Template ID (string) or inline template definition (dict)
        input_values: Input values for template placeholders
        time_range: Rolling range ('last_30_days') or date range
        model: Model to use - 'base' or 'pro'
        reducer_config: Custom reducer configuration for map-reduce
        show_thinking: Display THINKING messages (default True)
        show_planning: Display PLANNING messages (default True)
        show_actions: Display ACTION messages (default True)
        show_summary: Display summary after completion (default True)
        client: Optional httpx client (uses shared client if not provided)
    
    Returns:
        dict with: answer, messages, usage, message_types, tool_trajectory, final_plan
    """
    if client is None:
        client = get_client()
    
    result = {
        "answer": "",
        "messages": [],
        "usage": {},
        "message_types": [],
        "tool_trajectory": [],
        "final_plan": None,
        "sources": [],
    }
    
    payload = {
        "template": template,
        "model_name": model,
    }
    if input_values:
        payload["input"] = input_values
    if time_range:
        payload["time_range"] = time_range
    if reducer_config:
        payload["reducer_config"] = reducer_config
    
    # Print workflow header
    print("Executing workflow...")
    if isinstance(template, dict):
        print(f"Template: {template.get('name', 'Inline')}")
    else:
        print(f"Template ID: {template}")
    if input_values:
        print(f"Input: {input_values}")
    print("=" * 80)
    
    with client.stream("POST", "/v1/workflow/execute", json=payload) as response:
        response.raise_for_status()
        
        for event in parse_workflow_stream(response):
            delta = event.get("delta", {})
            msg_type = delta.get("type")
            role = delta.get("role", "assistant")
            result["messages"].append(event)
            
            # Track message types
            if msg_type:
                result["message_types"].append(msg_type)
            
            # Show role for sub-agent messages
            role_prefix = f"[{role}] " if role != "assistant" else ""
            
            if msg_type == "THINKING":
                content = delta.get("content", "")[:60]
                if show_thinking:
                    print(f"{role_prefix}[THINKING] {content}...")
            
            elif msg_type == "PLANNING":
                plan = delta.get("plan", {})
                result["final_plan"] = plan
                
                if show_planning:
                    title = plan.get("title", "Research Plan")
                    steps = plan.get("steps", [])
                    print(f"[PLANNING] {title}")
                    for step in steps:
                        status = step.get("status", "NOT_STARTED")
                        desc = step.get("description", "")[:50]
                        status_icon = {
                            "NOT_STARTED": "○",
                            "IN_PROGRESS": "◐",
                            "COMPLETED": "✓",
                            "SKIPPED": "⊘",
                            "FAILED": "✗"
                        }.get(status, "○")
                        print(f"  {status_icon} {desc}")
            
            elif msg_type == "ACTION":
                tool = delta.get("tool_name")
                result["tool_trajectory"].append(tool)
                if show_actions:
                    print(f"{role_prefix}[ACTION] {tool}")
            
            elif msg_type == "ANSWER":
                content = delta.get("content", "")
                result["answer"] += content
                print(content, end="", flush=True)
            
            elif msg_type == "GROUNDING":
                for ref in delta.get("references", []):
                    source = ref.get("source", {})
                    if source:
                        result["sources"].append({
                            "type": source.get("type"),
                            "headline": source.get("hd"),
                            "timestamp": source.get("ts"),
                            "source_name": source.get("src_name") or source.get("srcName"),
                            "url": source.get("url"),
                        })
            
            elif msg_type == "COMPLETE":
                usage = delta.get("usage", [])
                result["usage"] = {
                    "input_tokens": sum(u.get("input_tokens", 0) for u in usage),
                    "output_tokens": sum(u.get("output_tokens", 0) for u in usage),
                }
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Tokens: {result['usage']['input_tokens']:,} in / {result['usage']['output_tokens']:,} out")
    
    # Print research summary
    if show_summary:
        print_research_summary(result)
    
    return result




def execute_map_reduce(
    template: dict,
    input_list: list,
    reducer_config: dict,  # Required for map-reduce mode
    time_range: str = None,
    model: str = "base",
    show_summary: bool = True,
    client=None,
) -> dict:
    """
    Execute a workflow across multiple inputs in parallel.
    
    Key insight: pass a LIST of inputs instead of a single input.
    
    Args:
        template: Template definition
        input_list: List of input dicts - triggers map-reduce mode
        reducer_config: Required! Tells synthesizer how to combine results
        time_range: Optional time range
        model: 'base' or 'pro'
        show_summary: Display summary after completion (default True)
        client: Optional httpx client (uses shared client if not provided)
    """
    if client is None:
        client = get_client()
    
    result = {"answer": "", "worker_results": {}, "messages": [], "sources": [], "usage": {}}
    
    payload = {
        "template": template,
        "input": input_list,  # LIST triggers map-reduce mode!
        "model_name": model,
        "reducer_config": reducer_config,  # Required
    }
    if time_range:
        payload["time_range"] = time_range
    
    print(f"Map-Reduce: {len(input_list)} parallel workers")
    print(f"   Template: {template.get('name', 'Inline')}")
    print("=" * 80)
    
    current_role = None
    
    with client.stream("POST", "/v1/workflow/execute", json=payload) as response:
        response.raise_for_status()
        
        for event in parse_workflow_stream(response):
            delta = event.get("delta", {})
            msg_type = delta.get("type")
            role = delta.get("role", "assistant")
            result["messages"].append(event)
            
            if role != current_role:
                if role != "assistant":
                    print(f"\n[Worker: {role}]")
                else:
                    print(f"\n[Synthesizer]")
                current_role = role
            
            if msg_type == "THINKING":
                print(f"  [THINKING] {delta.get('content', '')[:50]}...")
            elif msg_type == "ACTION":
                print(f"  [ACTION] {delta.get('tool_name')}")
            elif msg_type == "ANSWER":
                content = delta.get("content", "")
                result["answer"] += content
                if role != "assistant":
                    result["worker_results"].setdefault(role, "")
                    result["worker_results"][role] += content
                else:
                    print(content, end="", flush=True)
            elif msg_type == "COMPLETE":
                usage = delta.get("usage", [])
                result["usage"] = {
                    "input_tokens": sum(u.get("input_tokens", 0) for u in usage),
                    "output_tokens": sum(u.get("output_tokens", 0) for u in usage),
                }
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Workers: {len(result['worker_results'])} | Tokens: {result['usage']['input_tokens']:,} in / {result['usage']['output_tokens']:,} out")
    
    if show_summary:
        print_research_summary(result)
    
    return result
