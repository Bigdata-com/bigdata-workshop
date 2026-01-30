"""
Chart Execution and Rendering

Helper functions for executing research with charts and rendering Vega-Lite visualizations.
"""

from typing import Optional

from .client import get_client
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
        effort: Research depth - 'lite', 'standard', or 'max-preview'
        model: Model to use - 'base' or 'pro' (pro recommended for charts)
        show_thinking: Display THINKING messages (default True)
        show_actions: Display ACTION messages (default True)
        show_summary: Display summary after completion (default True)
        client: Optional httpx client (uses shared client if not provided)
    
    Returns:
        dict with: answer, charts, code_executions, actions, usage,
                   message_types, tool_trajectory
    """
    if client is None:
        client = get_client()
    
    result = {
        "answer": "",
        "charts": [],
        "code_executions": [],
        "actions": [],
        "usage": {},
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
            msg = event.get("message", {})
            msg_type = msg.get("type")
            
            if msg_type:
                result["message_types"].append(msg_type)
            
            if msg_type == "THINKING":
                content = msg.get("content", "")[:60]
                if show_thinking:
                    print(f"[THINKING] {content}...")
            
            elif msg_type == "PLANNING":
                result["final_plan"] = msg.get("plan", {})
            
            elif msg_type == "ACTION":
                tool_name = msg.get("tool_name")
                result["actions"].append(tool_name)
                result["tool_trajectory"].append(tool_name)
                
                if show_actions:
                    print(f"[ACTION] {tool_name}")
                    
                    # Show code execution details
                    if tool_name == "python_code_execution":
                        args = msg.get("tool_arguments", {})
                        purpose = args.get("purpose", "")
                        code_preview = args.get("code", "")[:100]
                        print(f"         Purpose: {purpose}")
                        print(f"         Code: {code_preview}...")
            
            elif msg_type == "AUDIT":
                for trace in msg.get("audit_traces", []):
                    audit_type = trace.get("audit_type")
                    
                    if audit_type == "CodeExecutionAuditV1":
                        result["code_executions"].append(trace)
                        success = trace.get("success", False)
                        exec_time = trace.get("execution_time_ms", 0)
                        print(f"[AUDIT] Code execution: {'SUCCESS' if success else 'FAILED'} ({exec_time}ms)")
                    
                    elif audit_type == "ChartGenerationAuditV1":
                        print(f"[AUDIT] Chart generated: {trace.get('title')}")
            
            elif msg_type == "CHART":
                chart_data = {
                    "chart_id": msg.get("chart_id"),
                    "title": msg.get("title"),
                    "caption": msg.get("caption"),
                    "chart_type": msg.get("chart_type"),
                    "vega_lite_spec": msg.get("vega_lite_spec"),
                    "data_points": msg.get("data_points"),
                }
                result["charts"].append(chart_data)
                print(f"[CHART] {chart_data['title']} ({chart_data['chart_type']})")
            
            elif msg_type == "ANSWER":
                content = msg.get("content", "")
                result["answer"] += content
                print(content, end="", flush=True)
            
            elif msg_type == "COMPLETE":
                usage = msg.get("usage", [])
                result["usage"] = {
                    "input_tokens": sum(u.get("input_tokens", 0) for u in usage),
                    "output_tokens": sum(u.get("output_tokens", 0) for u in usage),
                }
                print(f"\n\n{'='*80}")
                print(f"[COMPLETE] Charts: {len(result['charts'])} | Code runs: {len(result['code_executions'])}")
    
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
