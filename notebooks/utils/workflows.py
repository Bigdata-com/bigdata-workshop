"""
Workflow Execution

Helper functions for executing workflow templates with streaming output.
"""

from typing import Optional

from .client import get_client
from .models import (
    SubAgentCompletedAuditV1,
    SubAgentStartedAuditV1,
    parse_audit_trace,
    parse_message,
)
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
        dict with: answer, messages, consumption, message_types, tool_trajectory, final_plan
    """
    if client is None:
        client = get_client()

    result = {
        "answer": "",
        "messages": [],
        "consumption": {},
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
            raw_delta = event.get("delta", {})
            msg = parse_message(raw_delta)
            result["messages"].append(event)

            # Track message types
            if msg.type:
                result["message_types"].append(msg.type)

            # Show role for sub-agent messages
            role_prefix = f"[{msg.role}] " if msg.role != "assistant" else ""

            if msg.type == "THINKING":
                if show_thinking:
                    print(f"{role_prefix}[THINKING] {msg.content[:60]}...")

            elif msg.type == "PLANNING":
                plan = msg.plan
                result["final_plan"] = {"title": plan.title, "steps": [{"description": s.description, "status": s.status} for s in plan.steps]}

                if show_planning:
                    print(f"[PLANNING] {plan.title}")
                    for step in plan.steps:
                        status_icon = {
                            "NOT_STARTED": "○",
                            "IN_PROGRESS": "◐",
                            "COMPLETED": "✓",
                            "SKIPPED": "⊘",
                            "FAILED": "✗"
                        }.get(step.status, "○")
                        print(f"  {status_icon} {step.description[:50]}")

            elif msg.type == "ACTION":
                result["tool_trajectory"].append(msg.tool_name)
                if show_actions:
                    print(f"{role_prefix}[ACTION] {msg.tool_name}")

            elif msg.type == "ANSWER":
                result["answer"] += msg.content
                print(msg.content, end="", flush=True)

            elif msg.type == "GROUNDING":
                for ref in msg.references:
                    if ref.source:
                        result["sources"].append({
                            "type": ref.source.type,
                            "headline": ref.source.hd,
                            "timestamp": ref.source.ts,
                            "source_name": ref.source.src_name,
                            "url": ref.source.url,
                        })

            elif msg.type == "AUDIT":
                for trace_data in msg.audit_traces:
                    trace = parse_audit_trace(trace_data)
                    if isinstance(trace, SubAgentStartedAuditV1):
                        print(f"{role_prefix}[AUDIT] Sub-agent started: {trace.agent_role} (step {trace.step_index})")
                        if trace.plan:
                            print(f"        Plan: {trace.plan.title}")
                            for i, step in enumerate(trace.plan.steps):
                                print(f"          {i+1}. {step.description}")
                    elif isinstance(trace, SubAgentCompletedAuditV1):
                        tokens = sum(c.input_tokens + c.output_tokens for c in trace.consumption)
                        print(f"{role_prefix}[AUDIT] Sub-agent completed: {'SUCCESS' if trace.success else 'FAILED'} ({tokens:,} tokens)")

            elif msg.type == "COMPLETE":
                items = msg.consumption
                result["consumption"] = {
                    "input_tokens": sum(c.input_tokens for c in items),
                    "output_tokens": sum(c.output_tokens for c in items),
                    "cached_tokens": sum(c.cached_tokens for c in items),
                }
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Tokens: {result['consumption']['input_tokens']:,} in / {result['consumption']['output_tokens']:,} out")

            elif msg.type == "TOOL_ERROR":
                tool = msg.tool_name or "unknown"
                print(f"{role_prefix}[TOOL_ERROR] {tool}: {msg.error}")

            elif msg.type == "LLM_RETRY":
                print(f"{role_prefix}[LLM_RETRY] {msg.message}")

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

    result = {"answer": "", "worker_results": {}, "messages": [], "sources": [], "consumption": {}}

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
            raw_delta = event.get("delta", {})
            msg = parse_message(raw_delta)
            result["messages"].append(event)

            if msg.role != current_role:
                if msg.role != "assistant":
                    print(f"\n[Worker: {msg.role}]")
                else:
                    print(f"\n[Synthesizer]")
                current_role = msg.role

            if msg.type == "THINKING":
                print(f"  [THINKING] {msg.content[:50]}...")
            elif msg.type == "ACTION":
                print(f"  [ACTION] {msg.tool_name}")
            elif msg.type == "ANSWER":
                result["answer"] += msg.content
                if msg.role != "assistant":
                    result["worker_results"].setdefault(msg.role, "")
                    result["worker_results"][msg.role] += msg.content
                else:
                    print(msg.content, end="", flush=True)
            elif msg.type == "AUDIT":
                for trace_data in msg.audit_traces:
                    trace = parse_audit_trace(trace_data)
                    if isinstance(trace, SubAgentStartedAuditV1):
                        print(f"  [AUDIT] Sub-agent started: {trace.agent_role} (step {trace.step_index})")
                        if trace.plan:
                            print(f"          Plan: {trace.plan.title}")
                    elif isinstance(trace, SubAgentCompletedAuditV1):
                        tokens = sum(c.input_tokens + c.output_tokens for c in trace.consumption)
                        print(f"  [AUDIT] Sub-agent completed: {'SUCCESS' if trace.success else 'FAILED'} ({tokens:,} tokens)")
            elif msg.type == "COMPLETE":
                items = msg.consumption
                result["consumption"] = {
                    "input_tokens": sum(c.input_tokens for c in items),
                    "output_tokens": sum(c.output_tokens for c in items),
                    "cached_tokens": sum(c.cached_tokens for c in items),
                }
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Workers: {len(result['worker_results'])} | Tokens: {result['consumption']['input_tokens']:,} in / {result['consumption']['output_tokens']:,} out")

    if show_summary:
        print_research_summary(result)

    return result
