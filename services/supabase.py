import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv(".env.local")

# --- Supabase (lazy initialization) ---
_supabase_client = None

def get_supabase():
    """Get Supabase client (lazy initialization for Docker build compatibility)."""
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(
            os.environ.get("SUPABASE_URL"),
            os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        )
    return _supabase_client

# SUPABASE FUNCTIONS

async def get_or_create_user(identifier: str):
    supabase = get_supabase()
    res = supabase.table("users").select("id").eq("identifier", identifier).execute()
    if res.data:
        return res.data[0]["id"]
    ins = supabase.table("users").insert({"identifier": identifier}).execute()
    return ins.data[0]["id"]


async def create_conversation(user_id: str):
    supabase = get_supabase()
    ins = supabase.table("conversations").insert({"user_id": user_id}).execute()
    return ins.data[0]["id"]


async def save_conversation_history(conversation_id: str, history):
    """Save all messages from session.history to Supabase one by one (preserves order)."""
    supabase = get_supabase()
    saved_count = 0

    for item in history.items:
        item_type = type(item).__name__
        if item_type != "ChatMessage":
            continue

        role = getattr(item, 'role', None)
        if not role:
            continue

        content = getattr(item, 'content', None)
        text_content = ""

        if content is None:
            continue
        elif isinstance(content, str):
            text_content = content
        elif isinstance(content, list):
            for block in content:
                if isinstance(block, str):
                    text_content += block
                elif hasattr(block, 'text'):
                    text_content += block.text
                elif isinstance(block, dict) and 'text' in block:
                    text_content += block['text']

        if text_content.strip():
            try:
                supabase.table("messages").insert({
                    "conversation_id": conversation_id,
                    "role": role,
                    "content": text_content
                }).execute()
                saved_count += 1
            except Exception as e:
                print(f"  ❌ Error saving message: {e}")

    print(f"✅ Saved {saved_count} messages to Supabase")