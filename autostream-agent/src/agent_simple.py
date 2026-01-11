"""
AutoStream Conversational AI Agent - Simple Version
Uses Google Generative AI directly for simplicity and reliability.
"""

import os
import re
from typing import Dict, List, Optional
from dataclasses import dataclass, field

import google.generativeai as genai

# Local imports
from rag_pipeline import retrieve_context, get_knowledge_base
from intent_detection import detect_intent, Intent
from tools import mock_lead_capture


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


@dataclass
class ConversationState:
    """State for the conversation."""
    messages: List[Dict[str, str]] = field(default_factory=list)
    intent: str = ""
    lead_info: Dict[str, Optional[str]] = field(default_factory=lambda: {"name": None, "email": None, "platform": None})
    lead_capture_mode: bool = False
    lead_captured: bool = False
    turn_count: int = 0


def extract_info_from_message(message: str, field: str) -> Optional[str]:
    """Extract specific information from user message."""
    message = message.strip()
    
    if field == "name":
        patterns = [
            r"(?:my name is|i'm|i am|call me|this is)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)",
            r"^([A-Za-z]+(?:\s+[A-Za-z]+)?)$",
        ]
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1).strip().title()
        if len(message.split()) <= 3 and message.replace(" ", "").isalpha():
            return message.title()
    
    elif field == "email":
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        match = re.search(email_pattern, message)
        if match:
            return match.group(0).lower()
    
    elif field == "platform":
        platforms = ["youtube", "instagram", "tiktok", "twitter", "x", "facebook", "twitch", "linkedin", "snapchat"]
        message_lower = message.lower()
        for platform in platforms:
            if platform in message_lower:
                return platform.title()
        if message_lower.strip() in platforms:
            return message.strip().title()
    
    return None


class AutoStreamAgentSimple:
    """Simple AutoStream Agent using Google Generative AI."""
    
    def __init__(self):
        api_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable not set")
        
        genai.configure(api_key=api_key)
        # Using gemini-2.5-flash which may have different rate limits
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        self.state = ConversationState()
        self.chat = self.model.start_chat(history=[])
    
    def _build_context(self, user_message: str) -> str:
        """Build context for the LLM based on current state."""
        context_parts = [SYSTEM_PROMPT]
        
        # Add RAG context for inquiries
        if self.state.intent in ["inquiry", "greeting"] or not self.state.lead_capture_mode:
            rag_context = retrieve_context(user_message)
            context_parts.append(f"\n\nRelevant Knowledge Base Information:\n{rag_context}")
        
        # Add lead capture status
        if self.state.lead_captured:
            li = self.state.lead_info
            context_parts.append(f"\n\n[LEAD CAPTURED SUCCESSFULLY] User info recorded: Name: {li['name']}, Email: {li['email']}, Platform: {li['platform']}. Thank them warmly!")
        elif self.state.lead_capture_mode:
            li = self.state.lead_info
            missing = []
            if not li["name"]:
                missing.append("name")
            elif not li["email"]:
                missing.append("email")
            elif not li["platform"]:
                missing.append("platform (YouTube, Instagram, TikTok, etc.)")
            
            if missing:
                context_parts.append(f"\n\n[LEAD CAPTURE MODE] Collected so far - Name: {li['name'] or 'Not yet'}, Email: {li['email'] or 'Not yet'}, Platform: {li['platform'] or 'Not yet'}. Ask for: {missing[0]}")
        elif self.state.intent == "high_intent":
            context_parts.append("\n\n[HIGH INTENT DETECTED] User wants to sign up. Start by asking for their name.")
        
        return "\n".join(context_parts)
    
    def chat_message(self, user_message: str) -> str:
        """Process a user message and return agent response."""
        self.state.turn_count += 1
        
        # Detect intent
        intent, confidence = detect_intent(user_message)
        self.state.intent = intent.value
        
        # Check for high intent to enter lead capture mode
        if intent == Intent.HIGH_INTENT and not self.state.lead_capture_mode:
            self.state.lead_capture_mode = True
        
        # If in lead capture mode, extract information
        if self.state.lead_capture_mode and not self.state.lead_captured:
            li = self.state.lead_info
            if not li["name"]:
                name = extract_info_from_message(user_message, "name")
                if name:
                    li["name"] = name
            elif not li["email"]:
                email = extract_info_from_message(user_message, "email")
                if email:
                    li["email"] = email
            elif not li["platform"]:
                platform = extract_info_from_message(user_message, "platform")
                if platform:
                    li["platform"] = platform
            
            # Check if all info collected
            if all([li["name"], li["email"], li["platform"]]):
                # Call the mock lead capture tool
                result = mock_lead_capture(li["name"], li["email"], li["platform"])
                self.state.lead_captured = result.get("success", False)
        
        # Build context and get response
        context = self._build_context(user_message)
        
        # Add message to history
        self.state.messages.append({"role": "user", "content": user_message})
        
        try:
            # Generate response
            prompt = f"{context}\n\nUser: {user_message}\n\nAssistant:"
            response = self.model.generate_content(prompt)
            response_text = response.text
        except Exception as e:
            response_text = f"I apologize, but I encountered an error: {str(e)}"
        
        self.state.messages.append({"role": "assistant", "content": response_text})
        
        return response_text
    
    def get_state_summary(self) -> dict:
        """Get current state summary."""
        return {
            "turn_count": self.state.turn_count,
            "current_intent": self.state.intent,
            "lead_capture_mode": self.state.lead_capture_mode,
            "lead_info": self.state.lead_info,
            "lead_captured": self.state.lead_captured
        }
    
    def reset(self):
        """Reset the conversation."""
        self.state = ConversationState()
        self.chat = self.model.start_chat(history=[])


def main():
    """Run the agent interactively."""
    print("=" * 60)
    print("🎬 AutoStream AI Assistant")
    print("=" * 60)
    print("Welcome! I'm here to help you with AutoStream's video editing tools.")
    print("Type 'quit' to exit, 'reset' to start over, 'status' to see state.\n")
    
    try:
        agent = AutoStreamAgentSimple()
    except ValueError as e:
        print(f"Error: {e}")
        print("Please set the GOOGLE_API_KEY environment variable.")
        return
    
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
                for k, v in status.items():
                    print(f"   {k}: {v}")
                print()
                continue
            
            response = agent.chat_message(user_input)
            print(f"\n🤖 Agent: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}\n")


if __name__ == "__main__":
    main()
