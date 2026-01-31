import httpx
from services.zoho_auth import zoho_headers, ZOHO_API_DOMAIN


# ZOHO CRM FUNCTIONS (called by the agent's tools)

async def zoho_search_contact(name: str) -> dict | None:
    """Search for a contact by name in Zoho CRM."""
    headers = await zoho_headers()
    async with httpx.AsyncClient() as client:
        # Uses Zoho's search endpoint with a word-based search
        res = await client.get(
            f"{ZOHO_API_DOMAIN}/crm/v8/Contacts/search",
            headers=headers,
            params={"word": name}  # Fixed: use 'word' directly
        )
        
        # Handle empty or invalid responses
        try:
            data = res.json()
        except Exception as e:
            print(f"  ⚠️ Zoho API returned invalid JSON for '{name}': {res.text[:200]}")
            print(f"  ❌ No contact found for '{name}'")
            return None
        print(f"  🔍 Zoho search for '{name}': {data}")  # Debug output
        if data.get("data"):
            contact = data["data"][0]
            print(f"  ✅ Found contact: {contact.get('Full_Name')} (id: {contact.get('id')})")
            return contact
        else:
            print(f"  ❌ No contact found for '{name}'")
    return None


async def zoho_create_contact(first_name: str, last_name: str) -> dict:
    """Create a new contact in Zoho CRM."""
    headers = await zoho_headers()
    async with httpx.AsyncClient() as client:
        res = await client.post(
            f"{ZOHO_API_DOMAIN}/crm/v8/Contacts",
            headers=headers,
            json={"data": [{
                "First_Name": first_name,
                "Last_Name": last_name,
            }]}
        )
        data = res.json()
        created = data["data"][0]
        contact_id = created["details"]["id"]
        print(f"  ✅ Created contact: {first_name} {last_name} (id: {contact_id})")
        return {"id": contact_id, "First_Name": first_name, "Last_Name": last_name}


async def zoho_create_case(contact_id: str, subject: str, description: str) -> dict:
    """Create a support case in Zoho CRM linked to a contact."""
    headers = await zoho_headers()
    
    payload = {"data": [{
        "Subject": subject,
        "Description": description,
        "Status": "New",
        "Priority": "Medium",
        "Case_Origin": "Phone",
        # Link to the contact - Related_To is a polymorphic lookup
        # Must include $se_module to specify which module the ID belongs to
        "$se_module": "Contacts",
        "Related_To": {"id": contact_id}
    }]}
    
    print(f"  📤 Creating case with payload: {payload}")
    
    async with httpx.AsyncClient() as client:
        res = await client.post(
            f"{ZOHO_API_DOMAIN}/crm/v8/Cases",
            headers=headers,
            json=payload
        )
        data = res.json()
        print(f"  📥 Zoho response: {data}")
        
        created = data["data"][0]
        case_id = created["details"]["id"]
        print(f"  ✅ Created case: {subject} (id: {case_id})")
        return {"id": case_id, "Subject": subject}


async def zoho_get_cases_for_contact(contact_id: str) -> list:
    """Get all open cases for a contact."""
    headers = await zoho_headers()
    
    # Using search API with criteria instead of COQL (to avoid OAuth scope issues)
    # Zoho Cases uses "Related_To" field to link to Contacts
    criteria = f"((Related_To:equals:{contact_id})and(Status:not_equal:Closed))"
    print(f"  🔍 Searching cases with criteria: {criteria}")
    
    async with httpx.AsyncClient() as client:
        res = await client.get(
            f"{ZOHO_API_DOMAIN}/crm/v8/Cases/search",
            headers=headers,
            params={"criteria": criteria}
        )
        
        # Handle empty or invalid responses
        try:
            data = res.json()
        except Exception as e:
            print(f"  ⚠️ Zoho API returned invalid JSON: {res.text[:200]}")
            print(f"  ✅ Found 0 open cases for contact {contact_id}")
            return []
        print(f"  📥 Search response: {data}")
        
        cases = data.get("data", [])
        print(f"  ✅ Found {len(cases)} open cases for contact {contact_id}")
        return cases