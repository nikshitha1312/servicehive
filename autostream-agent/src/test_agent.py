"""
Test script for AutoStream Agent - runs a complete conversation flow.
"""

import os
import sys
import warnings

# Suppress warnings
warnings.filterwarnings('ignore')

# Load API key from environment or .env file
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'))

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent_simple import AutoStreamAgentSimple

def run_conversation():
    """Run a complete test conversation."""
    print("=" * 70)
    print("🎬 AutoStream Agent - Full Conversation Test")
    print("=" * 70)
    
    # Test conversation
    messages = [
        "Hi, tell me about your pricing plans",
        "That sounds good, I want to try the Pro plan for my YouTube channel",
        "John Doe",
        "john@example.com",
        "YouTube"
    ]
    
    try:
        agent = AutoStreamAgentSimple()
        print("\n✅ Agent initialized successfully!\n")
        
        import time
        for i, msg in enumerate(messages, 1):
            print(f"\n{'─' * 70}")
            print(f"Turn {i}")
            print(f"{'─' * 70}")
            print(f"\n👤 User: {msg}")
            
            response = agent.chat_message(msg)
            print(f"\n🤖 Agent: {response}")
            
            # Show state
            state = agent.get_state_summary()
            print(f"\n📊 State: Intent={state['current_intent']}, Lead Mode={state['lead_capture_mode']}, Captured={state['lead_captured']}")
            print(f"   Lead Info: {state['lead_info']}")
            
            # Add delay between requests to avoid rate limiting
            if i < len(messages):
                print("\n⏳ Waiting 15 seconds to respect rate limits...")
                time.sleep(15)
        
        print("\n" + "=" * 70)
        print("✅ TEST COMPLETE!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_conversation()
