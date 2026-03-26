"""
Chart Execution and Rendering

Helper functions for executing research with charts and rendering Vega-Lite visualizations.

Note: Chart generation and code execution are preview features not yet part of
the stable public API contract. They use the CHART message type and
CodeExecutionAuditV1/ChartGenerationAuditV1 audit types which are not in the
public API's MessageType enum or AuditTraceUnion.
"""

from typing import Optional

from .client import get_client
from .models import parse_message
from .stream import parse_sse_stream
from .summary import print_research_summary


def execute_with_charts(
    message: str,
    effort: str = "standard",
    model: str = "pro",
    show_thinking: bool = True,
    show_actions: bool = True,
    show_summary: bool = True,
    client=None,
) -> dict:
    """
    Execute research with chart collection.

    Args:
        message: The research question (should request visualization)
        effort: Research depth - 'lite' or 'standard'
        model: Model to use - 'base' or 'pro' (pro recommended for charts)
        show_thinking: Display THINKING messages (default True)
        show_actions: Display ACTION messages (default True)
        show_summary: Display summary after completion (default True)
        client: Optional httpx client (uses shared client if not provided)

    Returns:
        dict with: answer, charts, code_executions, actions, consumption,
                   message_types, tool_trajectory
    """
    if client is None:
        client = get_client()

    result = {
        "answer": "",
        "charts": [],
        "code_executions": [],
        "actions": [],
        "consumption": {},
        "message_types": [],
        "tool_trajectory": [],
        "sources": [],
        "final_plan": None,
    }

    payload = {
        "message": message,
        "research_effort": effort,
        "model_name": model,
        "persistence_mode": "disabled",
    }

    print(f"Query: {message}")
    print(f"Effort: {effort} | Model: {model}")
    print("=" * 80)

    with client.stream("POST", "/v1/research-agent", json=payload) as response:
        response.raise_for_status()

        for event in parse_sse_stream(response):
            raw_msg = event.get("message", {})
            msg = parse_message(raw_msg)

            if msg.type:
                result["message_types"].append(msg.type)

            if msg.type == "THINKING":
                if show_thinking:
                    print(f"[THINKING] {msg.content[:60]}...")

            elif msg.type == "PLANNING":
                result["final_plan"] = {"title": msg.plan.title, "steps": [{"description": s.description, "status": s.status} for s in msg.plan.steps]}

            elif msg.type == "ACTION":
                result["actions"].append(msg.tool_name)
                result["tool_trajectory"].append(msg.tool_name)

                if show_actions:
                    print(f"[ACTION] {msg.tool_name}")

                    # Show code execution details
                    if msg.tool_name == "python_code_execution" and msg.tool_arguments:
                        purpose = msg.tool_arguments.get("purpose", "")
                        code_preview = msg.tool_arguments.get("code", "")[:100]
                        print(f"         Purpose: {purpose}")
                        print(f"         Code: {code_preview}...")

            elif msg.type == "AUDIT":
                for trace in msg.audit_traces:
                    audit_type = trace.get("audit_type")

                    if audit_type == "CodeExecutionAuditV1":
                        result["code_executions"].append(trace)
                        success = trace.get("success", False)
                        exec_time = trace.get("execution_time_ms", 0)
                        print(f"[AUDIT] Code execution: {'SUCCESS' if success else 'FAILED'} ({exec_time}ms)")

                    elif audit_type == "ChartGenerationAuditV1":
                        print(f"[AUDIT] Chart generated: {trace.get('title')}")

            elif msg.type == "CHART":
                # Preview feature: CHART message type
                chart_data = {
                    "chart_id": raw_msg.get("chart_id"),
                    "title": raw_msg.get("title"),
                    "caption": raw_msg.get("caption"),
                    "chart_type": raw_msg.get("chart_type"),
                    "vega_lite_spec": raw_msg.get("vega_lite_spec"),
                    "data_points": raw_msg.get("data_points"),
                }
                result["charts"].append(chart_data)
                print(f"[CHART] {chart_data['title']} ({chart_data['chart_type']})")

            elif msg.type == "ANSWER":
                result["answer"] += msg.content
                print(msg.content, end="", flush=True)

            elif msg.type == "COMPLETE":
                items = msg.consumption
                result["consumption"] = {
                    "input_tokens": sum(c.input_tokens for c in items),
                    "output_tokens": sum(c.output_tokens for c in items),
                    "cached_tokens": sum(c.cached_tokens for c in items),
                }
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Charts: {len(result['charts'])} | Code runs: {len(result['code_executions'])}")

            elif msg.type == "TOOL_ERROR":
                tool = msg.tool_name or "unknown"
                print(f"[TOOL_ERROR] {tool}: {msg.error}")

            elif msg.type == "LLM_RETRY":
                print(f"[LLM_RETRY] {msg.message}")

    if show_summary:
        print_research_summary(result)

    return result


def render_charts(charts: list, display_func=None) -> None:
    """
    Render Vega-Lite charts using Altair.

    Args:
        charts: List of chart dictionaries with 'vega_lite_spec' key
        display_func: Optional display function (defaults to IPython.display)
    """
    try:
        import altair as alt

        if display_func is None:
            from IPython.display import display
            display_func = display

        for chart in charts:
            spec = chart.get("vega_lite_spec", {})
            if spec:
                title = chart.get("title", "Untitled Chart")
                print(f"\n{title}")
                vega_chart = alt.Chart.from_dict(spec)
                display_func(vega_chart)

    except ImportError:
        import json
        print("Altair not installed. Install with: pip install altair vl-convert-python")
        print("\nRaw chart specifications:")
        for chart in charts:
            print(f"\n{chart.get('title', 'Untitled')}:")
            print(json.dumps(chart.get("vega_lite_spec", {}), indent=2)[:500])
