from fastapi import FastAPI, Request
from dotenv import load_dotenv
import os
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)

app = FastAPI()

@app.post("/vapi/webhook")
async def vapi_webhook(request: Request):
    payload = await request.json()

    event = payload.get("event")
    call = payload.get("call", {})

    print("📩 VAPI EVENT:", event)

    if event == "call.ended":
        data = {
            "call_id": call.get("id"),
            "assistant_id": call.get("assistantId"),
            "phone_number": call.get("customer", {}).get("number"),
            "customer_name": call.get("customer", {}).get("name"),
            "call_started_at": call.get("startedAt"),
            "call_ended_at": call.get("endedAt"),
            "call_duration_seconds": call.get("duration"),
            "call_status": call.get("status"),
            "end_reason": call.get("endedReason"),
            "transcript": call.get("transcript"),
            "recording_url": call.get("recordingUrl"),
            "raw_vapi_payload": payload
        }

        supabase.table("call_logs").insert(data).execute()
        print("✅ Call saved to Supabase")

    return {"status": "ok"}
