"""
AutoStream Agent Package
"""

from .agent import AutoStreamAgent, create_agent_graph
from .rag_pipeline import KnowledgeBase, retrieve_context, get_knowledge_base
from .intent_detection import detect_intent, Intent, is_high_intent
from .tools import mock_lead_capture, LeadCaptureManager, LeadInfo

__all__ = [
    "AutoStreamAgent",
    "create_agent_graph",
    "KnowledgeBase",
    "retrieve_context",
    "get_knowledge_base",
    "detect_intent",
    "Intent",
    "is_high_intent",
    "mock_lead_capture",
    "LeadCaptureManager",
    "LeadInfo"
]
