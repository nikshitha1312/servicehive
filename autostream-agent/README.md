# AutoStream AI Agent 🎬

A conversational AI agent for AutoStream - a SaaS platform providing automated video editing tools for content creators. Built with LangGraph for the ServiceHive Inflx platform.

## 🚀 Features

- **Intent Detection**: Classifies user messages into greeting, product inquiry, or high-intent lead
- **RAG-Powered Knowledge Retrieval**: Answers questions using a local knowledge base
- **Lead Capture Tool**: Collects user information (name, email, platform) and triggers mock API
- **State Management**: Maintains conversation context across multiple turns

## 📁 Project Structure

```
autostream-agent/
├── src/
│   ├── __init__.py          # Package initialization
│   ├── agent.py              # Main LangGraph agent implementation
│   ├── rag_pipeline.py       # RAG knowledge retrieval system
│   ├── intent_detection.py   # Intent classification module
│   └── tools.py              # Lead capture tools
├── knowledge_base/
│   └── knowledge.json        # Product knowledge base
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variables template
└── README.md                 # This file
```

## 🛠️ How to Run Locally

### Prerequisites

- Python 3.9 or higher
- Google API key (for Gemini 1.5 Flash)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/autostream-agent.git
   cd autostream-agent
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   # Create .env file
   copy .env.example .env
   
   # Edit .env and add your API key
   GOOGLE_API_KEY=your_api_key_here
   ```

5. **Run the agent**
   ```bash
   cd src
   python agent.py
   ```

## 💬 Example Conversation

```
You: Hi, tell me about your pricing.
🤖 Agent: Hello! Great to hear from you! AutoStream offers two plans:
   - Basic Plan: $29/month (10 videos/month, 720p resolution)
   - Pro Plan: $79/month (unlimited videos, 4K resolution, AI captions)

You: That sounds good, I want to try the Pro plan for my YouTube channel.
🤖 Agent: Excellent choice! I'd love to help you get started with the Pro plan. 
   May I have your name please?

You: John Doe
🤖 Agent: Nice to meet you, John! What's your email address?

You: john@example.com
🤖 Agent: Great! And which platform do you create content on?

You: YouTube
🤖 Agent: Perfect! Your registration is complete. Welcome to AutoStream Pro!
   [Lead captured successfully: John Doe, john@example.com, YouTube]
```

## 🏗️ Architecture Explanation (~200 words)

### Why LangGraph?

I chose **LangGraph** over AutoGen for several key reasons:

1. **Explicit State Management**: LangGraph provides a typed state schema (`AgentState`) that makes it easy to track conversation context, lead information, and capture status across turns. This is crucial for the 5-6 turn memory requirement.

2. **Graph-Based Workflow**: The directed graph architecture allows clear separation of concerns - intent detection → lead info processing → conditional lead capture → response generation. This makes the agent's behavior predictable and debuggable.

3. **Conditional Edges**: LangGraph's `add_conditional_edges` enables smart routing - the agent only triggers the lead capture tool when ALL required information is collected, preventing premature API calls.

4. **Production-Ready**: LangGraph is designed for production deployment with built-in support for persistence, streaming, and state checkpoints.

### State Management

The agent maintains a `AgentState` dictionary containing:
- `messages`: Full conversation history (supports 5-6+ turns)
- `intent`: Current detected user intent
- `lead_info`: Collected name, email, and platform
- `lead_capture_mode`: Boolean flag for lead collection phase
- `lead_captured`: Tracks successful API calls

This state persists across the entire conversation and enables context-aware responses.

## 📱 WhatsApp Deployment via Webhooks

To integrate this agent with WhatsApp, I would use the following approach:

### Architecture

```
WhatsApp User → WhatsApp Cloud API → Webhook Endpoint → AutoStream Agent → Response
```

### Implementation Steps

1. **Set up WhatsApp Business API**
   - Create a Meta Developer account
   - Set up a WhatsApp Business App
   - Configure webhook URL (e.g., `https://api.yourserver.com/webhook`)

2. **Create Webhook Endpoint**
   ```python
   from flask import Flask, request
   from agent import AutoStreamAgent
   
   app = Flask(__name__)
   sessions = {}  # Store agent instances per user
   
   @app.route('/webhook', methods=['POST'])
   def webhook():
       data = request.json
       phone_number = data['entry'][0]['changes'][0]['value']['messages'][0]['from']
       message = data['entry'][0]['changes'][0]['value']['messages'][0]['text']['body']
       
       # Get or create agent session
       if phone_number not in sessions:
           sessions[phone_number] = AutoStreamAgent()
       
       # Process message and get response
       response = sessions[phone_number].chat(message)
       
       # Send response via WhatsApp API
       send_whatsapp_message(phone_number, response)
       
       return 'OK', 200
   ```

3. **Session Management**
   - Use Redis or a database to persist agent state across server restarts
   - Implement session timeout (e.g., 30 minutes of inactivity)
   - Add rate limiting to prevent abuse

4. **Security Considerations**
   - Verify webhook signature from Meta
   - Use HTTPS for all communications
   - Sanitize user inputs before processing
   - Store sensitive data (emails) securely

## 📊 Evaluation Criteria Coverage

| Criteria | Implementation |
|----------|---------------|
| Intent Detection | `intent_detection.py` - Keyword + regex pattern matching |
| RAG Usage | `rag_pipeline.py` - JSON-based knowledge retrieval |
| State Management | LangGraph `AgentState` with message history |
| Tool Calling | `mock_lead_capture()` triggered only after all info collected |
| Code Clarity | Modular structure with clear separation of concerns |
| Deployability | Webhook integration guide provided |

## 📄 License

MIT License - Feel free to use and modify for your projects.

## 👤 Author

Built for ServiceHive Machine Learning Intern Assignment
