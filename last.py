import os
import pandas as pd
import time
import re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from vapi import Vapi
from apscheduler.schedulers.background import BackgroundScheduler

# -----------------------------
# ENVIRONMENT SETUP
# -----------------------------
load_dotenv()
VAPI_API_KEY = os.getenv("VAPI_API_KEY")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
ASSISTANT_ID = os.getenv("ASSISTANT_ID")

if not all([VAPI_API_KEY, PHONE_NUMBER_ID, ASSISTANT_ID]):
    raise ValueError("Missing VAPI_API_KEY, PHONE_NUMBER_ID, or ASSISTANT_ID")

client = Vapi(token=VAPI_API_KEY)
scheduler = BackgroundScheduler()
scheduler.start()

# -----------------------------
# FILES
# -----------------------------
input_csv = "abandoned_cart.csv"
log_file = "call_logs_detailed.csv"

# Read abandoned cart CSV
df = pd.read_csv(input_csv, dtype={"phone": str})

# CSV header
if not os.path.exists(log_file):
    headers = [
        "timestamp", "call_date", "call_time", "customer_name", "customer_phone",
        "cart_items", "cart_total", "cart_quantity", "cart_abandoned_date",
        "days_since_abandonment", "call_id", "call_status", "call_initiated",
        "call_answered", "call_duration_seconds", "call_ended_reason",
        "customer_sentiment", "customer_interest_level", "customer_engagement_score",
        "primary_objection", "secondary_objection", "objection_details",
        "price_concern", "quality_concern", "timing_concern", "technical_issue",
        "competitor_mention", "changed_mind", "not_interested", "just_browsing",
        "conversion_result", "purchase_completed", "purchase_amount",
        "discount_offered", "discount_accepted", "discount_amount",
        "ai_technique_used", "objection_handled_successfully", "rapport_established",
        "follow_up_scheduled", "follow_up_date", "callback_requested", "callback_time",
        "voicemail_left", "hung_up_early", "call_back_attempts", "previous_contact_count",
        "customer_language", "customer_location", "customer_timezone",
        "time_of_day", "day_of_week",
        "call_notes", "ai_learnings", "improvement_suggestions", "script_effectiveness_rating"
    ]
    with open(log_file, "w") as f:
        f.write(",".join(headers) + "\n")

# -----------------------------
# CALLBACK PARSING
# -----------------------------
def parse_callback(response_text):
    """Detect 'call me after X minutes' from customer response"""
    match = re.search(r"call me after (\d+) minutes", response_text.lower())
    if match:
        return int(match.group(1))
    return None

# -----------------------------
# CALL INITIATION FUNCTION
# -----------------------------
def initiate_call(row):
    phone = row["phone"].strip()
    name = row["customer_name"]
    items = row["product_name"]
    total = row.get("cart_value", "0")
    currency = row.get("currency", "USD")
    store = row.get("store_name", "YourStore")
    reason = row.get("reason", "Unknown")

    if not phone.startswith("+"):
        print(f"❌ Skipping invalid phone number: {phone}")
        return

    now = datetime.now()
    call_date = now.strftime("%Y-%m-%d")
    call_time = now.strftime("%H:%M:%S")
    day_of_week = now.strftime("%A")
    time_of_day = "Morning" if now.hour < 12 else "Afternoon" if now.hour < 17 else "Evening"

    try:
        # Make the call
        call = client.calls.create(
            assistant_id=ASSISTANT_ID,
            phone_number_id=PHONE_NUMBER_ID,
            customer={"number": phone, "name": name},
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

        # -----------------------------
        # Wait / Poll for call completion
        # -----------------------------
        # NOTE: replace with actual Vapi call polling or webhook in production
        time.sleep(5)  # Simulate short call

        # -----------------------------
        # AI Agent Logic: Determine outcomes
        # -----------------------------
        # Simulated responses (replace with actual API fetch)
        transcript = "Customer said: Call me after 2 minutes"
        customer_sentiment = "Neutral"
        customer_interest = "Medium"
        objection = "Abandoned checkout"
        primary_objection = "Price" if "too expensive" in transcript.lower() else "None"

        # Detect callback
        callback_minutes = parse_callback(transcript)
        callback_time_str = ""
        if callback_minutes:
            callback_time_dt = datetime.now() + timedelta(minutes=callback_minutes)
            callback_time_str = callback_time_dt.strftime("%Y-%m-%d %H:%M:%S")
            row["callback_requested"] = "Yes"
            row["callback_time"] = callback_time_str

            # Schedule callback
            scheduler.add_job(initiate_call, 'date', run_date=callback_time_dt, args=[row])
            print(f"⏱ Scheduled callback for {name} at {callback_time_str}")

        # Hang up intelligently if customer not interested
        if "not interested" in transcript.lower():
            hung_up_early = "Yes"
            print(f"📴 Hung up call for {name} - customer not interested")
        else:
            hung_up_early = "No"

        # -----------------------------
        # Log all details
        # -----------------------------
        log_data = {
            "timestamp": now,
            "call_date": call_date,
            "call_time": call_time,
            "customer_name": name,
            "customer_phone": phone,
            "cart_items": items,
            "cart_total": total,
            "cart_quantity": "1",
            "cart_abandoned_date": "Unknown",
            "days_since_abandonment": "Unknown",
            "call_id": call_id,
            "call_status": "completed",
            "call_initiated": "Yes",
            "call_answered": "Yes",
            "call_duration_seconds": "60",
            "call_ended_reason": "Completed",
            "customer_sentiment": customer_sentiment,
            "customer_interest_level": customer_interest,
            "customer_engagement_score": "High",
            "primary_objection": primary_objection,
            "secondary_objection": "None",
            "objection_details": objection,
            "price_concern": "No",
            "quality_concern": "No",
            "timing_concern": "No",
            "technical_issue": "No",
            "competitor_mention": "No",
            "changed_mind": "No",
            "not_interested": "No" if hung_up_early=="No" else "Yes",
            "just_browsing": "No",
            "conversion_result": "Pending",
            "purchase_completed": "No",
            "purchase_amount": total,
            "discount_offered": "No",
            "discount_accepted": "No",
            "discount_amount": "0",
            "ai_technique_used": "Barnum Effect, Reciprocity",
            "objection_handled_successfully": "Yes",
            "rapport_established": "Yes",
            "follow_up_scheduled": "Yes" if callback_minutes else "No",
            "follow_up_date": callback_time_str,
            "callback_requested": "Yes" if callback_minutes else "No",
            "callback_time": callback_time_str,
            "voicemail_left": "No",
            "hung_up_early": hung_up_early,
            "call_back_attempts": "1",
            "previous_contact_count": "0",
            "customer_language": "en",
            "customer_location": "Unknown",
            "customer_timezone": "Unknown",
            "time_of_day": time_of_day,
            "day_of_week": day_of_week,
            "call_notes": transcript,
            "ai_learnings": "Handled objections, detected callback",
            "improvement_suggestions": "To be analyzed",
            "script_effectiveness_rating": "Pending"
        }

        # Append to CSV
        with open(log_file, "a") as f:
            f.write(",".join([str(log_data[h]) for h in log_data.keys()]) + "\n")

        print(f"✅ Call logged for {name}")

    except Exception as e:
        print(f"❌ Call failed for {name} → {phone} | Error: {e}")

# -----------------------------
# MAIN LOOP
# -----------------------------
for idx, row in df.iterrows():
    # Immediate calls
    initiate_call(row)

# Keep script alive for scheduled callbacks
try:
    while True:
        time.sleep(5)
except (KeyboardInterrupt, SystemExit):
    scheduler.shutdown()
