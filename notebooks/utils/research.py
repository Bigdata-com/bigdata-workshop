"""
Research Agent Execution

Helper functions for executing research queries with streaming output.
"""

from typing import Optional

from .client import get_client
from .models import (
    CompleteMessage,
    GroundingReference,
    TokenTierConsumption,
    SubAgentStartedAuditV1,
    SubAgentCompletedAuditV1,
    parse_audit_trace,
    parse_message,
)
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
        effort: Research depth - 'lite' or 'standard'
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
        dict with: answer, sources, grounding, actions, consumption, chat_id,
                   checkpoint_id, message_types, tool_trajectory, final_plan
    """
    if client is None:
        client = get_client()

    result = {
        "answer": "",
        "sources": [],
        "grounding": [],
        "actions": [],
        "consumption": {},
        "chat_id": None,
        "checkpoint_id": None,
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
            raw_msg = event.get("message", {})
            msg = parse_message(raw_msg)

            # Track all message types
            if msg.type:
                result["message_types"].append(msg.type)

            if msg.type == "THINKING":
                if show_thinking:
                    print(f"[THINKING] {msg.content}...")

            elif msg.type == "PLANNING":
                plan = msg.plan
                result["final_plan"] = {"title": plan.title, "steps": [{"description": s.description, "status": s.status} for s in plan.steps]}

                if show_planning:
                    print(f"\n[PLANNING] {plan.title}")
                    for i, step in enumerate(plan.steps, 1):
                        status_icon = {
                            "NOT_STARTED": "○",
                            "IN_PROGRESS": "◐",
                            "COMPLETED": "✓",
                            "SKIPPED": "⊘",
                            "FAILED": "✗"
                        }.get(step.status, "○")
                        print(f"  {status_icon} Step {i}: {step.description} [{step.status}]")
                    print()

            elif msg.type == "ACTION":
                result["actions"].append(msg.tool_name)
                result["tool_trajectory"].append(msg.tool_name)
                if show_actions:
                    print(f"[ACTION] {msg.tool_name}")

            elif msg.type == "ANSWER":
                result["answer"] += msg.content
                print(msg.content, end="", flush=True)

            elif msg.type == "GROUNDING":
                for ref in msg.references:
                    result["grounding"].append(ref)
                    if ref.source:
                        result["sources"].append({
                            "type": ref.source.type,
                            "headline": ref.source.hd,
                            "timestamp": ref.source.ts,
                            "source_name": ref.source.src_name,
                            "url": ref.source.url,
                        })

            elif msg.type == "COMPLETE":
                items = msg.consumption
                result["consumption"] = {
                    "input_tokens": sum(c.input_tokens for c in items),
                    "output_tokens": sum(c.output_tokens for c in items),
                    "cached_tokens": sum(c.cached_tokens for c in items),
                }
                result["checkpoint_id"] = msg.checkpoint_id
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Sources: {len(result['sources'])} | Tools: {len(set(result['actions']))}")
                print(f"Chat ID: {result['chat_id']}")

            elif msg.type == "TOOL_ERROR":
                tool = msg.tool_name or "unknown"
                print(f"[TOOL_ERROR] {tool}: {msg.error}")

            elif msg.type == "LLM_RETRY":
                print(f"[LLM_RETRY] {msg.message}")

            elif msg.type == "ERROR":
                print(f"\n[ERROR] {msg.error}")

    # Print research summary
    if show_summary:
        print_research_summary(result)

    return result
