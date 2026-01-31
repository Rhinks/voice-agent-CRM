# Voice Agent CRM

A voice-powered customer support agent that integrates with Zoho CRM.

## What it does

- Takes voice calls via LiveKit
- Looks up customers in Zoho CRM
- Creates support cases for customer issues
- Retrieves existing case status
- Saves conversation history to Supabase

## Setup

1. Copy `.env.local.example` to `.env.local` and fill in your credentials
2. Install dependencies: `uv sync`
3. Run the agent: `uv run agent.py dev`

## Project Structure

```
├── agent.py              # Main entrypoint + Assistant class
├── services/
│   ├── zoho_auth.py      # Zoho OAuth token management
│   ├── zoho_crm.py       # Zoho CRM API functions
│   └── supabase.py       # Supabase database functions
└── .env.local            # Environment variables (not in git)
```

## Tech Stack

- **LiveKit** - Real-time voice/video
- **OpenAI Realtime** - Voice AI model
- **Zoho CRM** - Customer & case management
- **Supabase** - Conversation storage
