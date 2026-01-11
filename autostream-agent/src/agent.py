"""
AutoStream Conversational AI Agent using LangGraph
This is the main agent implementation with state management and tool execution.
"""

import os
import re
from typing import TypedDict, Annotated, List, Optional
from datetime import datetime

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

# LangChain imports
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

# Local imports
from rag_pipeline import retrieve_context, get_knowledge_base
from intent_detection import detect_intent, Intent, is_high_intent
from tools import mock_lead_capture, LeadInfo


# State definition for the conversation
class AgentState(TypedDict):
    """State schema for the AutoStream agent."""
    messages: Annotated[List, add_messages]  # Conversation history
    intent: str  # Current detected intent
    lead_info: dict  # Lead information being collected
    lead_capture_mode: bool  # Whether we're in lead capture mode
    lead_captured: bool  # Whether lead has been successfully captured
    turn_count: int  # Number of conversation turns


# System prompt for the agent
SYSTEM_PROMPT = """You are a friendly and professional sales assistant for AutoStream, an AI-powered SaaS platform that provides automated video editing tools for content creators.

Your responsibilities:
1. Greet users warmly and professionally
2. Answer questions about AutoStream's pricing and features accurately
3. Identify users who show high intent to sign up
4. When a user shows interest in signing up, collect their information (name, email, and creator platform)

IMPORTANT RULES:
- Always be helpful, concise, and professional
- Use the provided knowledge base context to answer product questions
- When you detect high intent (user wants to sign up/try the product), start the lead capture process
- Ask for ONE piece of information at a time (first name, then email, then platform)
- Only confirm lead capture after collecting ALL three pieces of information
- Never make up information not in the knowledge base

AutoStream Pricing:
- Basic Plan: $29/month (10 videos/month, 720p resolution)
- Pro Plan: $79/month (unlimited videos, 4K resolution, AI captions)

Policies:
- No refunds after 7 days
- 24/7 support only on Pro plan
"""


def create_llm():
    """Create the LLM instance."""
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY environment variable not set. Please set it with your Gemini API key.")
    
    return ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=api_key,
        temperature=0.7,
        convert_system_message_to_human=True
    )


def extract_info_from_message(message: str, field: str) -> Optional[str]:
    """Extract specific information from user message."""
    message = message.strip()
    
    if field == "name":
        # Try to extract name patterns
        patterns = [
            r"(?:my name is|i'm|i am|call me|this is)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)",
            r"^([A-Za-z]+(?:\s+[A-Za-z]+)?)$",  # Just a name
        ]
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1).strip().title()
        # If message is short and looks like a name
        if len(message.split()) <= 3 and message.replace(" ", "").isalpha():
            return message.title()
    
    elif field == "email":
        # Extract email
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        match = re.search(email_pattern, message)
        if match:
            return match.group(0).lower()
    
    elif field == "platform":
        # Extract platform
        platforms = ["youtube", "instagram", "tiktok", "twitter", "x", "facebook", "twitch", "linkedin", "snapchat"]
        message_lower = message.lower()
        for platform in platforms:
            if platform in message_lower:
                return platform.title()
        # If message is just a platform name
        if message_lower.strip() in platforms:
            return message.strip().title()
    
    return None


def detect_intent_node(state: AgentState) -> AgentState:
    """Node to detect user intent from the latest message."""
    messages = state.get("messages", [])
    if not messages:
        return state
    
    # Get the last human message
    last_message = None
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            last_message = msg.content
            break
    
    if not last_message:
        return state
    
    # Detect intent
    intent, confidence = detect_intent(last_message)
    
    # Update state
    new_state = dict(state)
    new_state["intent"] = intent.value
    new_state["turn_count"] = state.get("turn_count", 0) + 1
    
    return new_state


def process_lead_info_node(state: AgentState) -> AgentState:
    """Node to process and extract lead information from messages."""
    messages = state.get("messages", [])
    lead_info = state.get("lead_info", {"name": None, "email": None, "platform": None})
    lead_capture_mode = state.get("lead_capture_mode", False)
    
    if not messages:
        return state
    
    # Get the last human message
    last_message = None
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            last_message = msg.content
            break
    
    if not last_message:
        return state
    
    new_state = dict(state)
    new_lead_info = dict(lead_info)
    
    # Check if we should enter lead capture mode
    if state.get("intent") == Intent.HIGH_INTENT.value and not lead_capture_mode:
        new_state["lead_capture_mode"] = True
        lead_capture_mode = True
    
    # If in lead capture mode, try to extract information
    if lead_capture_mode:
        # Try to extract missing fields
        if not new_lead_info.get("name"):
            name = extract_info_from_message(last_message, "name")
            if name:
                new_lead_info["name"] = name
        
        if not new_lead_info.get("email"):
            email = extract_info_from_message(last_message, "email")
            if email:
                new_lead_info["email"] = email
        
        if not new_lead_info.get("platform"):
            platform = extract_info_from_message(last_message, "platform")
            if platform:
                new_lead_info["platform"] = platform
    
    new_state["lead_info"] = new_lead_info
    return new_state


def should_capture_lead(state: AgentState) -> str:
    """Determine if we should capture the lead or continue conversation."""
    lead_info = state.get("lead_info", {})
    lead_captured = state.get("lead_captured", False)
    
    if lead_captured:
        return "respond"
    
    # Check if all info is collected
    if all([lead_info.get("name"), lead_info.get("email"), lead_info.get("platform")]):
        return "capture"
    
    return "respond"


def capture_lead_node(state: AgentState) -> AgentState:
    """Node to execute the lead capture tool."""
    lead_info = state.get("lead_info", {})
    
    # Call the mock lead capture function
    result = mock_lead_capture(
        name=lead_info.get("name", ""),
        email=lead_info.get("email", ""),
        platform=lead_info.get("platform", "")
    )
    
    new_state = dict(state)
    new_state["lead_captured"] = result.get("success", False)
    
    return new_state


def generate_response_node(state: AgentState) -> AgentState:
    """Node to generate the agent's response."""
    messages = state.get("messages", [])
    intent = state.get("intent", "inquiry")
    lead_info = state.get("lead_info", {"name": None, "email": None, "platform": None})
    lead_capture_mode = state.get("lead_capture_mode", False)
    lead_captured = state.get("lead_captured", False)
    
    # Get the last human message for context retrieval
    last_message = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            last_message = msg.content
            break
    
    # Build the context for the LLM
    context_parts = [SYSTEM_PROMPT]
    
    # Add RAG context for inquiries
    if intent in ["inquiry", Intent.INQUIRY.value]:
        rag_context = retrieve_context(last_message)
        context_parts.append(f"\n\nRelevant Knowledge Base Information:\n{rag_context}")
    
    # Add lead capture status
    if lead_captured:
        context_parts.append(f"\n\n[LEAD CAPTURED SUCCESSFULLY] The user's information has been recorded: Name: {lead_info.get('name')}, Email: {lead_info.get('email')}, Platform: {lead_info.get('platform')}. Thank them and confirm their registration.")
    elif lead_capture_mode:
        missing_fields = []
        if not lead_info.get("name"):
            missing_fields.append("name")
        elif not lead_info.get("email"):
            missing_fields.append("email")
        elif not lead_info.get("platform"):
            missing_fields.append("platform (YouTube, Instagram, TikTok, etc.)")
        
        if missing_fields:
            context_parts.append(f"\n\n[LEAD CAPTURE MODE] The user wants to sign up. Currently collected: Name: {lead_info.get('name', 'Not provided')}, Email: {lead_info.get('email', 'Not provided')}, Platform: {lead_info.get('platform', 'Not provided')}. Please ask for their {missing_fields[0]}.")
    elif intent in ["high_intent", Intent.HIGH_INTENT.value]:
        context_parts.append("\n\n[HIGH INTENT DETECTED] The user shows interest in signing up. Start collecting their information by asking for their name first.")
    
    system_message = "\n".join(context_parts)
    
    # Prepare messages for LLM
    llm_messages = [SystemMessage(content=system_message)]
    
    # Add conversation history (last 10 messages for context)
    for msg in messages[-10:]:
        llm_messages.append(msg)
    
    # Generate response
    try:
        llm = create_llm()
        response = llm.invoke(llm_messages)
        response_content = response.content
    except Exception as e:
        response_content = f"I apologize, but I'm having trouble processing your request. Error: {str(e)}"
    
    # Add response to messages
    new_state = dict(state)
    new_messages = list(messages)
    new_messages.append(AIMessage(content=response_content))
    new_state["messages"] = new_messages
    
    return new_state


def create_agent_graph() -> StateGraph:
    """Create the LangGraph agent workflow."""
    
    # Create the graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("detect_intent", detect_intent_node)
    workflow.add_node("process_lead_info", process_lead_info_node)
    workflow.add_node("capture_lead", capture_lead_node)
    workflow.add_node("respond", generate_response_node)
    
    # Set entry point
    workflow.set_entry_point("detect_intent")
    
    # Add edges
    workflow.add_edge("detect_intent", "process_lead_info")
    workflow.add_conditional_edges(
        "process_lead_info",
        should_capture_lead,
        {
            "capture": "capture_lead",
            "respond": "respond"
        }
    )
    workflow.add_edge("capture_lead", "respond")
    workflow.add_edge("respond", END)
    
    return workflow.compile()


class AutoStreamAgent:
    """Main agent class for AutoStream conversational AI."""
    
    def __init__(self):
        self.graph = create_agent_graph()
        self.state = {
            "messages": [],
            "intent": "",
            "lead_info": {"name": None, "email": None, "platform": None},
            "lead_capture_mode": False,
            "lead_captured": False,
            "turn_count": 0
        }
    
    def chat(self, user_message: str) -> str:
        """Process a user message and return the agent's response."""
        # Add user message to state
        self.state["messages"].append(HumanMessage(content=user_message))
        
        # Run the graph
        result = self.graph.invoke(self.state)
        
        # Update state
        self.state = result
        
        # Get the last AI message
        for msg in reversed(result["messages"]):
            if isinstance(msg, AIMessage):
                return msg.content
        
        return "I'm sorry, I couldn't process your request."
    
    def get_state_summary(self) -> dict:
        """Get a summary of the current state."""
        return {
            "turn_count": self.state.get("turn_count", 0),
            "current_intent": self.state.get("intent", ""),
            "lead_capture_mode": self.state.get("lead_capture_mode", False),
            "lead_info": self.state.get("lead_info", {}),
            "lead_captured": self.state.get("lead_captured", False)
        }
    
    def reset(self):
        """Reset the agent state."""
        self.state = {
            "messages": [],
            "intent": "",
            "lead_info": {"name": None, "email": None, "platform": None},
            "lead_capture_mode": False,
            "lead_captured": False,
            "turn_count": 0
        }


def main():
    """Main function to run the agent in interactive mode."""
    print("=" * 60)
    print("🎬 AutoStream AI Assistant")
    print("=" * 60)
    print("Welcome! I'm here to help you with AutoStream's video editing tools.")
    print("Type 'quit' to exit, 'reset' to start over, 'status' to see state.\n")
    
    agent = AutoStreamAgent()
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() == 'quit':
                print("\nThank you for chatting with AutoStream! Goodbye! 👋")
                break
            
            if user_input.lower() == 'reset':
                agent.reset()
                print("\n🔄 Conversation reset. Let's start fresh!\n")
                continue
            
            if user_input.lower() == 'status':
                status = agent.get_state_summary()
                print("\n📊 Agent State:")
                print(f"   Turn Count: {status['turn_count']}")
                print(f"   Current Intent: {status['current_intent']}")
                print(f"   Lead Capture Mode: {status['lead_capture_mode']}")
                print(f"   Lead Info: {status['lead_info']}")
                print(f"   Lead Captured: {status['lead_captured']}\n")
                continue
            
            response = agent.chat(user_input)
            print(f"\n🤖 Agent: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}\n")


if __name__ == "__main__":
    main()
