"""
Intent Detection Module for AutoStream Agent
Classifies user intent into: greeting, inquiry, or high_intent
"""

from enum import Enum
from typing import Tuple
import re


class Intent(Enum):
    """User intent categories."""
    GREETING = "greeting"
    INQUIRY = "inquiry"
    HIGH_INTENT = "high_intent"


# Keywords for intent classification
GREETING_KEYWORDS = [
    "hi", "hello", "hey", "good morning", "good afternoon", "good evening",
    "howdy", "greetings", "sup", "what's up", "yo"
]

INQUIRY_KEYWORDS = [
    "price", "pricing", "cost", "plan", "feature", "how much", "tell me about",
    "what is", "what are", "can you", "do you", "explain", "info", "information",
    "details", "difference", "compare", "refund", "support", "help", "question"
]

HIGH_INTENT_KEYWORDS = [
    "sign up", "signup", "subscribe", "buy", "purchase", "try", "start",
    "interested", "want to", "i want", "i'd like", "i would like", "get started",
    "join", "enroll", "register", "ready", "let's go", "count me in",
    "i'm in", "take", "choose", "select", "go with", "proceed"
]

# Additional context patterns for high intent
HIGH_INTENT_PATTERNS = [
    r"i('d| would)? (like|want|love) to (try|use|get|start|subscribe|sign up)",
    r"(sign|signing) (me )?up",
    r"(i'm|im|i am) (interested|ready)",
    r"(can i|how do i) (sign up|subscribe|start|get started)",
    r"(take|choose|select|go with).*(plan|basic|pro)",
    r"for my (youtube|instagram|tiktok|channel)",
    r"(sounds|looks) (good|great|perfect|awesome)",
]


def detect_intent(message: str) -> Tuple[Intent, float]:
    """
    Detect the intent of a user message.
    
    Returns:
        Tuple of (Intent, confidence_score)
    """
    message_lower = message.lower().strip()
    
    # Score for each intent
    greeting_score = 0
    inquiry_score = 0
    high_intent_score = 0
    
    # Check for greeting keywords
    for keyword in GREETING_KEYWORDS:
        if keyword in message_lower:
            greeting_score += 1
            # If the message is just a greeting, boost the score
            if len(message_lower.split()) <= 3:
                greeting_score += 2
    
    # Check for inquiry keywords
    for keyword in INQUIRY_KEYWORDS:
        if keyword in message_lower:
            inquiry_score += 1
    
    # Check for high intent keywords
    for keyword in HIGH_INTENT_KEYWORDS:
        if keyword in message_lower:
            high_intent_score += 2
    
    # Check for high intent patterns (regex)
    for pattern in HIGH_INTENT_PATTERNS:
        if re.search(pattern, message_lower):
            high_intent_score += 3
    
    # Determine the primary intent
    scores = {
        Intent.GREETING: greeting_score,
        Intent.INQUIRY: inquiry_score,
        Intent.HIGH_INTENT: high_intent_score
    }
    
    # Get the highest scoring intent
    max_intent = max(scores, key=scores.get)
    max_score = scores[max_intent]
    
    # If no clear intent, default to inquiry (most useful for a sales agent)
    if max_score == 0:
        return Intent.INQUIRY, 0.5
    
    # Calculate confidence (normalized)
    total_score = sum(scores.values())
    confidence = max_score / total_score if total_score > 0 else 0.5
    
    return max_intent, confidence


def is_high_intent(message: str) -> bool:
    """Quick check if message shows high purchase intent."""
    intent, confidence = detect_intent(message)
    return intent == Intent.HIGH_INTENT and confidence > 0.4


def get_intent_description(intent: Intent) -> str:
    """Get a human-readable description of the intent."""
    descriptions = {
        Intent.GREETING: "User is greeting/starting conversation",
        Intent.INQUIRY: "User is asking about product/pricing/features",
        Intent.HIGH_INTENT: "User shows high intent to purchase/sign up"
    }
    return descriptions.get(intent, "Unknown intent")


if __name__ == "__main__":
    # Test intent detection
    test_messages = [
        "Hi there!",
        "Hello, how are you?",
        "What are your pricing plans?",
        "Tell me about the Pro plan features",
        "I want to sign up for the Pro plan",
        "That sounds good, I'd like to try it for my YouTube channel",
        "Can I get a refund?",
        "I'm interested in subscribing",
        "Let's go with the Pro plan",
    ]
    
    print("Intent Detection Tests:\n")
    for msg in test_messages:
        intent, confidence = detect_intent(msg)
        print(f"Message: '{msg}'")
        print(f"  Intent: {intent.value} (confidence: {confidence:.2f})")
        print(f"  Description: {get_intent_description(intent)}\n")
