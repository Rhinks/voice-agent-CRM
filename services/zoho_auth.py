import os
import httpx
from dotenv import load_dotenv

load_dotenv(".env.local")


# --- Zoho CRM Config ---
ZOHO_CLIENT_ID = os.environ.get("ZOHO_CLIENT_ID")
ZOHO_CLIENT_SECRET = os.environ.get("ZOHO_CLIENT_SECRET")
ZOHO_REFRESH_TOKEN = os.environ.get("ZOHO_REFRESH_TOKEN")
ZOHO_API_DOMAIN = os.environ.get("ZOHO_API_DOMAIN", "https://www.zohoapis.in")
ZOHO_ACCOUNTS_URL = os.environ.get("ZOHO_ACCOUNTS_URL", "https://accounts.zoho.in")

# In-memory cache for access token (expires every hour)
zoho_token_cache = {"access_token": None, "expires_at": 0}


async def get_zoho_access_token() -> str:
    """
    Get a valid Zoho access token.
    Uses cached token if still valid, otherwise refreshes using the refresh token.
    Access tokens expire every 3600 seconds (1 hour).
    """
    import time
    if zoho_token_cache["access_token"] and time.time() < zoho_token_cache["expires_at"]:
        return zoho_token_cache["access_token"]

    # Refresh the token
    async with httpx.AsyncClient() as client:
        res = await client.post(
            f"{ZOHO_ACCOUNTS_URL}/oauth/v2/token",
            data={
                "client_id": ZOHO_CLIENT_ID,
                "client_secret": ZOHO_CLIENT_SECRET,
                "grant_type": "refresh_token",
                "refresh_token": ZOHO_REFRESH_TOKEN,
            }
        )
        data = res.json()

        if "access_token" not in data:
            raise Exception(f"Failed to refresh Zoho token: {data}")

        zoho_token_cache["access_token"] = data["access_token"]
        zoho_token_cache["expires_at"] = time.time() + data.get("expires_in", 3600) - 60  # 60s buffer
        print(f"✅ Zoho token refreshed, expires in {data.get('expires_in', 3600)}s")
        return zoho_token_cache["access_token"]


async def zoho_headers() -> dict:
    token = await get_zoho_access_token()
    return {
        "Authorization": f"Zoho-oauthtoken {token}",
        "Content-Type": "application/json"
    }

