import os
import pandas as pd
import time
from datetime import datetime
from dotenv import load_dotenv
from vapi import Vapi
from supabase import create_client

# Load .env
load_dotenv()

# Vapi credentials
VAPI_API_KEY = os.getenv("VAPI_API_KEY")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
ASSISTANT_ID = os.getenv("ASSISTANT_ID")

# Supabase credentials
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

# Validate keys
if not all([VAPI_API_KEY, PHONE_NUMBER_ID, ASSISTANT_ID, SUPABASE_URL, SUPABASE_KEY]):
    raise ValueError("Missing one or more environment variables: VAPI/SUPABASE keys")

# Initialize clients
vapi_client = Vapi(token=VAPI_API_KEY)
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Load abandoned cart CSV
df = pd.read_csv("abandoned_cart.csv", dtype={"phone": str})
print(f"🚀 Loaded {len(df)} customers from CSV.")

# Iterate over customers
for idx, row in df.iterrows():
    phone = row["phone"].strip()
    name = row["name"]
    items = row["items"]
    total = row["total"]
    reason = row.get("reason", "Unknown")
    language = row.get("language", "en")

    if not phone.startswith("+"):
        print(f"❌ Skipping invalid phone number: {phone}")
        continue

    now = datetime.now()
    call_date = now.strftime("%Y-%m-%d")
    call_time = now.strftime("%H:%M:%S")

    try:
        # Create call in Vapi
        call = vapi_client.calls.create(
            assistant_id=ASSISTANT_ID,
            phone_number_id=PHONE_NUMBER_ID,
            customer={"number": phone, "name": name},
            assistant_overrides={
                "variableValues": {
                    "customerName": name,
                    "items": items,
                    "total": total,
                    "cartReason": reason,
                    "language": language,
                    "callDate": call_date,
                    "callTime": call_time
                }
            }
        )

        call_id = getattr(call, "id", "unknown")

        # Prepare log data matching Supabase table
        log_data = {
            "call_id": call_id,
            "assistant_id": ASSISTANT_ID,
            "phone_number": phone,
            "customer_name": name,
            "call_started_at": None,
            "call_ended_at": None,
            "call_duration_seconds": 0,
            "call_status": "initiated",
            "end_reason": None,
            "purchase_completed": False,
            "follow_up_required": False,
            "call_date": call_date,
            "call_time": call_time,
            "cart_items": items,
            "cart_total": total,
            "cart_quantity": items.split("x")[1] if "x" in items else "1",
            "cart_abandoned_date": None,
            "days_since_abandonment": None,
            "call_answered": "Pending",
            "customer_sentiment": None,
            "customer_interest_level": None,
            "customer_engagement_score": None,
            "ai_learnings": None,
            "improvement_suggestions": None,
            "script_effectiveness_rating": None
        }

        # Insert into Supabase
        response = supabase.table("call_logs").insert(log_data).execute()
        if response.status_code == 201:
            print(f"✅ Call logged in Supabase for {name}")
        else:
            print(f"❌ Failed to log call: {response.data}")

        # Small delay to avoid rate limits
        time.sleep(2)

    except Exception as e:
        print(f"❌ Call failed for {name} → {phone}: {str(e)}")
        # Optional: log error to Supabase as well
        error_data = {
            "call_id": "N/A",
            "assistant_id": ASSISTANT_ID,
            "phone_number": phone,
            "customer_name": name,
            "call_status": "failed",
            "end_reason": str(e),
            "call_date": call_date,
            "call_time": call_time
        }
        supabase.table("call_logs").insert(error_data).execute()

print("✅ All customers processed!")
