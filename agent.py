import logging
import os
import httpx
from dotenv import load_dotenv
from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io, JobContext, function_tool, RunContext
from livekit.plugins import openai, noise_cancellation
from supabase import create_client
from services.supabase import get_or_create_user, create_conversation, save_conversation_history
from services.zoho_crm import zoho_search_contact, zoho_create_contact, zoho_create_case, zoho_get_cases_for_contact
from livekit.plugins import tavus
from livekit.plugins import google, noise_cancellation

# Suppress noisy debug logs
logging.getLogger("hpack").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("h2").setLevel(logging.WARNING)

load_dotenv(".env.local")


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a professional customer support assistant. 
            You only speak English or Arabic. If the user speaks any other language, politely ask them to switch to English or Arabic.

            You can help customers with the following:
            1. Look up or create their contact record
            2. Create a support case if they have a problem or complaint
            3. Check the status of their existing support cases

            CRITICAL RULES:
            - ALWAYS use lookup_contact FIRST when a customer provides their name
            - ONLY use create_contact if lookup_contact returns "No contact found" AND the user confirms they want to be added
            - NEVER create a contact without first attempting to look them up
            - If a customer says their name should already be in the system, you MUST use lookup_contact, not create_contact

            When a customer tells you their name, use the lookup_contact tool to find them.
            If they are not found, ask if they want to be added as a new contact.
            If they report an issue or complaint, offer to create a support case for them.
            If they ask about existing issues, look up their cases.

            Keep responses concise and natural since this is a voice conversation.
            Do not use any formatting, bullet points, or special characters."""
        )
        # State storage (since context.userdata is having issues)
        self.zoho_contact_id = None
        self.zoho_contact_name = None

    @function_tool()
    async def lookup_contact(self, context: RunContext, name: str) -> str:
        """Look up a customer contact by their name in the CRM system.

        Args:
            name: The full name or partial name of the customer to search for.
        """
        print(f"\n🔧 Tool called: lookup_contact(name='{name}')")
        contact = await zoho_search_contact(name)

        if contact:
            # Store contact_id in instance for later use
            self.zoho_contact_id = contact.get("id")
            self.zoho_contact_name = contact.get("Full_Name")
            return f"Found contact: {contact.get('Full_Name')}. Contact ID: {contact.get('id')}."
        else:
            return f"No contact found with the name '{name}'. Would you like me to create a new contact for this person?"

    @function_tool()
    async def create_contact(self, context: RunContext, first_name: str, last_name: str) -> str:
        """Create a new customer contact in the CRM system.
        ONLY call this if lookup_contact has been called first and returned no results.
        Also, prevents creating a new contact if one is already associated with the session.

        Args:
            first_name: The customer's first name.
            last_name: The customer's last name.
        """
        print(f"\n🔧 Tool called: create_contact(first_name='{first_name}', last_name='{last_name}')")
        if self.zoho_contact_id:
            return f"A contact ({self.zoho_contact_name}) is already associated with this session. Cannot create a new one."

        contact = await zoho_create_contact(first_name, last_name)

        self.zoho_contact_id = contact["id"]
        self.zoho_contact_name = f"{first_name} {last_name}"
        return f"Successfully created a new contact for {first_name} {last_name}."

    @function_tool()
    async def create_support_case(self, context: RunContext, subject: str, description: str) -> str:
        """Create a support case in the CRM for a customer's issue or complaint.
        Only call this if a contact has already been looked up or created.

        Args:
            subject: A short summary of the issue (one line).
            description: A detailed description of the customer's problem.
        """
        print(f"\n🔧 Tool called: create_support_case(subject='{subject}')")
        contact_id = self.zoho_contact_id

        if not contact_id:
            return "I need to look up or create a contact first before creating a support case. Could you please provide your name?"

        case = await zoho_create_case(contact_id, subject, description)
        return f"I've created a support case for you. Your case subject is: {subject}. Our team will look into this."

    @function_tool()
    async def get_my_cases(self, context: RunContext) -> str:
        """Retrieve all open support cases for the current customer.
        Only call this if a contact has already been looked up or created.
        """
        print(f"\n🔧 Tool called: get_my_cases()")
        contact_id = self.zoho_contact_id
        contact_name = self.zoho_contact_name or "this contact"

        if not contact_id:
            return "I need to look up your contact first. Could you please provide your name?"

        cases = await zoho_get_cases_for_contact(contact_id)

        if not cases:
            return f"There are no open support cases for {contact_name} at the moment."

        # Format cases for voice (no bullet points or formatting)
        summary = f"Here are the open cases for {contact_name}. "
        for i, case in enumerate(cases, 1):
            summary += f"Case {i}: {case.get('Subject', 'No subject')}. Status: {case.get('Status', 'Unknown')}. Priority: {case.get('Priority', 'Unknown')}. "

        return summary


# ============================================================
# MAIN AGENT ENTRYPOINT
# ============================================================

server = AgentServer()


@server.rtc_session()
async def my_agent(ctx: JobContext):
    # Get user identifier
    user_identifier = None
    for p in ctx.room.remote_participants.values():
        user_identifier = p.identity
        break
    if not user_identifier:
        user_identifier = "unknown-user"

    print(f"\n👤 User: {user_identifier}")
    user_id = await get_or_create_user(user_identifier)
    conversation_id = await create_conversation(user_id)
    print(f"💬 Created conversation: {conversation_id}")

    session = AgentSession(
        llm=google.realtime.RealtimeModel(
            model="gemini-2.5-flash-native-audio-latest",
            instructions=Assistant().instructions,
            voice="Puck",
        )
    )

    avatar = tavus.AvatarSession(
        replica_id="r1a4e22fa0d9",  # ID of the Tavus replica to use
        persona_id="pafbddf87a2b",  # ID of the Tavus persona to use (see preceding section for configuration details)
    )

    # Save conversation to Supabase when session ends
    async def save_transcript_on_shutdown():
        print(f"\n{'='*60}")
        print(f"💾 SESSION ENDING - Saving conversation history")
        print(f"{'='*60}")
        try:
            await save_conversation_history(conversation_id, session.history)
        except Exception as e:
            print(f"❌ Error saving conversation: {e}")
            import traceback
            traceback.print_exc()

    ctx.add_shutdown_callback(save_transcript_on_shutdown)

    await avatar.start(session, room=ctx.room)

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            audio_output=room_io.AudioOutputOptions(sample_rate=48000),
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
                ),
            ),
        ),
        room_output_options=room_io.RoomOutputOptions(),
    )

    # Assistant greeting
    await session.generate_reply(
        instructions="Greet the user warmly and ask for their name so you can look them up in the system. Keep it natural and friendly."
    )


if __name__ == "__main__":
    agents.cli.run_app(server)




    