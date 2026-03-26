"""
Pydantic models for BigData Agent API streaming responses.

These models mirror the public API contract defined in the backend's
public_docs/ directory. They provide type-safe parsing of SSE streaming
events instead of raw dict access.
"""

from enum import StrEnum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class MessageType(StrEnum):
    """Types of messages in the streaming response."""

    THINKING = "THINKING"
    ACTION = "ACTION"
    ANSWER = "ANSWER"
    COMPLETE = "COMPLETE"
    ERROR = "ERROR"
    AUDIT = "AUDIT"
    GROUNDING = "GROUNDING"
    TOOL_ERROR = "TOOL_ERROR"
    PLANNING = "PLANNING"
    LLM_RETRY = "LLM_RETRY"
    STRUCTURED_OUTPUT = "STRUCTURED_OUTPUT"


# ---------------------------------------------------------------------------
# Shared models
# ---------------------------------------------------------------------------

class TokenTierConsumption(BaseModel):
    """Token usage for a specific model tier."""

    type: str  # "base" or "pro"
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0


class Step(BaseModel):
    """A single step in a research plan."""

    description: str = ""
    status: str = "NOT_STARTED"


class Plan(BaseModel):
    """A research plan with ordered steps."""

    title: str = ""
    steps: List[Step] = []


class ReferenceSource(BaseModel):
    """A source document or web result referenced by a grounding citation."""

    type: Optional[str] = None
    hd: Optional[str] = None
    ts: Optional[str] = None
    src_name: Optional[str] = None
    url: Optional[str] = None


class GroundingReference(BaseModel):
    """A citation linking a span of answer text to its source."""

    start: int = 0
    end: int = 0
    tool_name: str = ""
    audit_id: str = ""
    source: Optional[ReferenceSource] = None


# ---------------------------------------------------------------------------
# Message models — one per MessageType
# ---------------------------------------------------------------------------

class BaseMessage(BaseModel):
    """Base fields present on every streaming message."""

    type: str
    role: str = "assistant"
    message_id: Optional[str] = None


class ThinkingMessage(BaseMessage):
    """The agent's intermediate reasoning while researching."""

    content: str = ""


class ActionMessage(BaseMessage):
    """Notification that the agent is invoking a tool."""

    tool_name: str = ""
    tool_arguments: Optional[Dict[str, Any]] = None


class AnswerMessage(BaseMessage):
    """A chunk of the agent's final answer text."""

    content: str = ""


class CompleteMessage(BaseMessage):
    """Signals that the agent has finished processing the request."""

    consumption: List[TokenTierConsumption] = []
    checkpoint_id: Optional[str] = None


class ErrorMessage(BaseMessage):
    """An unrecoverable error during processing."""

    error: str = ""


class AuditMessage(BaseMessage):
    """Detailed trace data from tool executions."""

    audit_traces: List[Dict[str, Any]] = []


class GroundingMessage(BaseMessage):
    """Citations linking answer text spans to their sources."""

    references: List[GroundingReference] = []


class ToolErrorMessage(BaseMessage):
    """A recoverable error from a specific tool."""

    error: str = ""
    tool_name: Optional[str] = None


class PlanningMessage(BaseMessage):
    """Updates to the agent's research plan."""

    plan: Plan = Plan()


class LlmRetryMessage(BaseMessage):
    """Notification that the agent is retrying a failed operation."""

    message: str = ""


class StructuredOutputMessage(BaseMessage):
    """Structured data extracted from the research results."""

    json_schema: Dict[str, Any] = {}
    content: Union[Dict[str, Any], List[Any]] = {}


# ---------------------------------------------------------------------------
# Audit trace models
# ---------------------------------------------------------------------------

class SearchAuditV1(BaseModel):
    """Audit trace for a search operation."""

    audit_type: str = "SearchAuditV1"
    tool_id: str = ""
    query: Dict[str, Any] = {}
    results: List[Dict[str, Any]] = []


class SubAgentStartedAuditV1(BaseModel):
    """Audit trace emitted when a sub-agent begins its research task."""

    audit_type: str = "SubAgentStartedAuditV1"
    tool_id: str = ""
    agent_role: str = ""
    plan: Optional[Plan] = None
    step_index: int = 0


class SubAgentCompletedAuditV1(BaseModel):
    """Audit trace emitted when a sub-agent finishes its research task."""

    audit_type: str = "SubAgentCompletedAuditV1"
    tool_id: str = ""
    success: bool = False
    consumption: List[TokenTierConsumption] = []


AUDIT_TYPE_MAP: Dict[str, type[BaseModel]] = {
    "SearchAuditV1": SearchAuditV1,
    "SubAgentStartedAuditV1": SubAgentStartedAuditV1,
    "SubAgentCompletedAuditV1": SubAgentCompletedAuditV1,
}


def parse_audit_trace(data: dict) -> BaseModel:
    """Parse a raw audit trace dict into the appropriate typed model."""
    audit_type = data.get("audit_type", "")
    model_class = AUDIT_TYPE_MAP.get(audit_type)
    if model_class:
        return model_class(**data)
    return data  # Return raw dict for unknown audit types


# ---------------------------------------------------------------------------
# Response envelopes
# ---------------------------------------------------------------------------

class ResearchAgentEvent(BaseModel):
    """A single streaming event from the Research Agent endpoint."""

    chat_id: Optional[str] = None
    message: Dict[str, Any] = {}


class WorkflowStreamingEvent(BaseModel):
    """A single streaming event from the Workflow Execute endpoint."""

    request_id: str = ""
    execution_id: str = ""
    delta: Dict[str, Any] = {}


# ---------------------------------------------------------------------------
# Message parser
# ---------------------------------------------------------------------------

MESSAGE_TYPE_MAP: Dict[str, type[BaseMessage]] = {
    MessageType.THINKING: ThinkingMessage,
    MessageType.ACTION: ActionMessage,
    MessageType.ANSWER: AnswerMessage,
    MessageType.COMPLETE: CompleteMessage,
    MessageType.ERROR: ErrorMessage,
    MessageType.AUDIT: AuditMessage,
    MessageType.GROUNDING: GroundingMessage,
    MessageType.TOOL_ERROR: ToolErrorMessage,
    MessageType.PLANNING: PlanningMessage,
    MessageType.LLM_RETRY: LlmRetryMessage,
    MessageType.STRUCTURED_OUTPUT: StructuredOutputMessage,
}


def parse_message(data: dict) -> BaseMessage:
    """Parse a raw message dict into the appropriate typed message model."""
    msg_type = data.get("type", "")
    model_class = MESSAGE_TYPE_MAP.get(msg_type, BaseMessage)
    return model_class(**data)
