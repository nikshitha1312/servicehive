"""
Main entry point for the AutoStream Agent.
Run this file to start the interactive chatbot.
"""

import os
import sys

# Add src to path if running directly
if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'))


def check_api_key():
    """Check if the API key is configured."""
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key or api_key == "your_google_api_key_here":
        print("\n" + "=" * 60)
        print("⚠️  GOOGLE API KEY NOT CONFIGURED")
        print("=" * 60)
        print("\nTo run the full AI agent, you need to:")
        print("1. Get an API key from: https://makersuite.google.com/app/apikey")
        print("2. Create a .env file in the project root")
        print("3. Add: GOOGLE_API_KEY=your_actual_api_key")
        print("\nAlternatively, run the demo to see how the agent works:")
        print("   python demo.py")
        print("=" * 60 + "\n")
        return False
    return True


def run_interactive_agent():
    """Run the interactive agent with LLM support."""
    from agent_simple import AutoStreamAgentSimple
    
    print("=" * 60)
    print("🎬 AutoStream AI Assistant")
    print("=" * 60)
    print("Welcome! I'm here to help you with AutoStream's video editing tools.")
    print("Type 'quit' to exit, 'reset' to start over, 'status' to see state.\n")
    
    agent = AutoStreamAgentSimple()
    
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
            
            response = agent.chat_message(user_input)
            print(f"\n🤖 Agent: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            print("Make sure your GOOGLE_API_KEY is set correctly.\n")


def run_demo_mode():
    """Run the demo without requiring an API key."""
    from demo import demo_conversation, test_components
    
    print("\nSelect mode:")
    print("1. Full conversation demo")
    print("2. Component tests")
    print()
    
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "2":
        test_components()
    else:
        demo_conversation()


def main():
    """Main function to run the agent."""
    print("\n🎬 AutoStream Conversational AI Agent")
    print("=" * 40)
    
    if check_api_key():
        print("\nAPI Key detected! Starting interactive agent...\n")
        run_interactive_agent()
    else:
        print("\nWould you like to run in demo mode instead? (y/n): ", end="")
        choice = input().strip().lower()
        if choice == 'y':
            run_demo_mode()
        else:
            print("\nPlease configure your API key and try again.")
            sys.exit(1)


if __name__ == "__main__":
    main()
