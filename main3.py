import os
import pandas as pd
import time
from datetime import datetime
from dotenv import load_dotenv
from vapi import Vapi

# Load .env
load_dotenv()

VAPI_API_KEY = os.getenv("VAPI_API_KEY")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
ASSISTANT_ID = os.getenv("ASSISTANT_ID")

if not all([VAPI_API_KEY, PHONE_NUMBER_ID, ASSISTANT_ID]):
    raise ValueError("Missing VAPI_API_KEY, PHONE_NUMBER_ID, or ASSISTANT_ID in .env")

# Initialize Vapi client
client = Vapi(token=VAPI_API_KEY)

# Load abandoned cart CSV (ensure phone is read as string)
df = pd.read_csv("abandoned_cart.csv", dtype={"phone": str})

# Enhanced log file
log_file = "call_logs_detailed.csv"

# Create detailed CSV header if it doesn't exist
if not os.path.exists(log_file):
    headers = [
        "timestamp", "call_date", "call_time",
        "customer_name", "customer_phone",
        "cart_items", "cart_total",
        "cart_quantity", "cart_abandoned_date", "days_since_abandonment",
        "call_id", "call_status", "call_initiated", "call_answered",
        "call_duration_seconds", "call_ended_reason",
        "customer_sentiment", "customer_interest_level", "customer_engagement_score",
        "primary_objection", "secondary_objection", "objection_details",
        "price_concern", "quality_concern", "timing_concern",
        "technical_issue", "competitor_mention", "changed_mind",
        "not_interested", "just_browsing",
        "conversion_result", "purchase_completed", "purchase_amount",
        "discount_offered", "discount_accepted", "discount_amount",
        "ai_technique_used", "objection_handled_successfully",
        "rapport_established", "follow_up_scheduled", "follow_up_date",
        "callback_requested", "voicemail_left", "hung_up_early",
        "call_back_attempts", "previous_contact_count",
        "customer_language", "customer_location", "customer_timezone",
        "time_of_day", "day_of_week",
        "call_notes", "ai_learnings", "improvement_suggestions", "script_effectiveness_rating"
    ]
    with open(log_file, "w") as f:
        f.write(",".join(headers) + "\n")

print(f"🚀 Starting enhanced call tracking for {len(df)} abandoned carts...\n")
print(f"📊 Detailed analytics will be saved to: {log_file}\n")

# Iterate over customers
for idx, row in df.iterrows():
    phone = row["phone"].strip()
    name = row["customer_name"]
    items = row["product_name"]
    total = row.get("cart_value", "0")
    currency = row.get("currency", "USD")
    store = row.get("store_name", "YourStore")
    reason = row.get("reason", "Unknown")

    if not phone.startswith("+"):
        print(f"❌ Skipping invalid phone number: {phone}")
        continue

    now = datetime.now()
    call_date = now.strftime("%Y-%m-%d")
    call_time = now.strftime("%H:%M:%S")
    day_of_week = now.strftime("%A")
    time_of_day = "Morning" if now.hour < 12 else "Afternoon" if now.hour < 17 else "Evening"

    try:
        # Create call
        call = client.calls.create(
            assistant_id=ASSISTANT_ID,
            phone_number_id=PHONE_NUMBER_ID,
            customer={
                "number": phone,
                "name": name
            },
            assistant_overrides={
                "variableValues": {
                    "customer_name": name,
                    "product_name": items,
                    "cart_value": total,
                    "currency": currency,
                    "store_name": store
                }
            }
        )

        call_id = getattr(call, "id", "unknown")

        # Initialize log data
        log_data = {
            "timestamp": now,
            "call_date": call_date,
            "call_time": call_time,
            "customer_name": name,
            "customer_phone": phone,
            "cart_items": items,
            "cart_total": total,
            "cart_quantity": items.split("x")[1] if "x" in items else "1",
            "cart_abandoned_date": "Unknown",
            "days_since_abandonment": "Unknown",
            "call_id": call_id,
            "call_status": "initiated",
            "call_initiated": "Yes",
            "call_answered": "Pending",
            "call_duration_seconds": "0",
            "call_ended_reason": "in_progress",
            "customer_sentiment": "Pending",
            "customer_interest_level": "Pending",
            "customer_engagement_score": "Pending",
            "primary_objection": "Pending",
            "secondary_objection": "None",
            "objection_details": "Pending",
            "price_concern": "No",
            "quality_concern": "No",
            "timing_concern": "No",
            "technical_issue": "No",
            "competitor_mention": "No",
            "changed_mind": "No",
            "not_interested": "No",
            "just_browsing": "No",
            "conversion_result": "Pending",
            "purchase_completed": "No",
            "purchase_amount": "0",
            "discount_offered": "No",
            "discount_accepted": "No",
            "discount_amount": "0",
            "ai_technique_used": "Barnum Effect, Reciprocity",
            "objection_handled_successfully": "Pending",
            "rapport_established": "Pending",
            "follow_up_scheduled": "No",
            "follow_up_date": "None",
            "callback_requested": "No",
            "voicemail_left": "No",
            "hung_up_early": "No",
            "call_back_attempts": "1",
            "previous_contact_count": "0",
            "customer_language": "Pending",
            "customer_location": "Unknown",
            "customer_timezone": "Unknown",
            "time_of_day": time_of_day,
            "day_of_week": day_of_week,
            "call_notes": f"Call initiated to {name} for {items}",
            "ai_learnings": "To be updated after call completion",
            "improvement_suggestions": "To be analyzed",
            "script_effectiveness_rating": "Pending"
        }

        # Write log
        with open(log_file, "a") as f:
            f.write(",".join([str(log_data[h]) for h in log_data.keys()]) + "\n")

        print(f"✅ Call initiated for {name} → {phone} | Call ID: {call_id}")
        time.sleep(2)  # avoid rate limiting

    except Exception as e:
        error_log = log_data.copy()
        error_log.update({
            "call_status": "failed",
            "call_answered": "No",
            "call_ended_reason": f"Error: {e}",
            "technical_issue": "Yes",
            "objection_details": str(e),
            "conversion_result": "Failed",
            "ai_technique_used": "None - Call Failed",
            "call_notes": f"Call failed: {str(e)}"
        })
        with open(log_file, "a") as f:
            f.write(",".join([str(error_log[h]) for h in error_log.keys()]) + "\n")
        print(f"❌ Call failed for {name} → {phone} | Error: {e}")

print("="*70)
print(f"✓ Completed processing {len(df)} customers")
print(f"✓ Detailed call logs saved to: {log_file}")
print("="*70)
