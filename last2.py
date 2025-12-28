import os
import pandas as pd
import time
import re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from vapi import Vapi
from apscheduler.schedulers.background import BackgroundScheduler

# -----------------------------
# ENV
# -----------------------------
load_dotenv()

VAPI_API_KEY = os.getenv("VAPI_API_KEY")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
ASSISTANT_ID = os.getenv("ASSISTANT_ID")
END_CALL_TOOL_ID = "6598f14c-a920-4440-b92d-4df442342068"

client = Vapi(token=VAPI_API_KEY)

scheduler = BackgroundScheduler()
scheduler.start()

# -----------------------------
# CSV
# -----------------------------
df = pd.read_csv("abandoned_cart.csv", dtype={"phone": str})

# -----------------------------
# HELPERS
# -----------------------------
def parse_callback_minutes(text):
    """
    Extract minutes 1–10 only
    """
    text = text.lower()
    match = re.search(r"after\s+([1-9]|10)\s*(minute|minutes|min)", text)
    if match:
        return int(match.group(1))
    return None


def end_call(row):
    try:
        client.tools.run(
            tool_id=END_CALL_TOOL_ID,
            input_data={"customer_name": row["customer_name"]}
        )
        print(f"📴 Call ended for {row['customer_name']}")
    except Exception as e:
        print("❌ End call failed:", e)


# -----------------------------
# TRANSCRIPT HANDLER
# -----------------------------
def handle_transcript(row, transcript, is_callback=False):
    transcript = transcript.lower()
    print(f"🗣 Customer: {transcript}")

    # NOT INTERESTED
    if "not interested" in transcript:
        print("❌ Customer not interested")
        end_call(row)
        return

    # CALLBACK REQUEST
    minutes = parse_callback_minutes(transcript)
    if minutes:
        count = row.get("callback_count", 0)

        if count >= 2:
            print("🚫 Max callback attempts reached")
            end_call(row)
            return

        callback_time = datetime.now() + timedelta(minutes=minutes)

        row["callback_count"] = count + 1
        row["callback_time"] = callback_time.strftime("%Y-%m-%d %H:%M:%S")

        print(
            f"💬 AI says: Sure {row['customer_name']}, I’ve noted that. "
            f"I’ll call you back in {minutes} minutes. Talk to you soon."
        )

        scheduler.add_job(
            initiate_callback_call,
            "date",
            run_date=callback_time,
            args=[row]
        )

        print(f"⏰ Countdown started for {minutes} minutes")
        end_call(row)
        return

    # INTERESTED
    if "yes" in transcript or "interested" in transcript:
        print("✅ Customer interested")
        end_call(row)
        return


# -----------------------------
# CALL FUNCTIONS
# -----------------------------
def initiate_call(row, is_callback=False):
    name = row["customer_name"]
    phone = row["phone"]

    print(f"📞 Calling: {name}")

    client.calls.create(
        assistant_id=ASSISTANT_ID,
        phone_number_id=PHONE_NUMBER_ID,
        customer={
            "number": phone,
            "name": name
        },
        assistant_overrides={
            "variableValues": {
                "customer_name": name,
                "product_name": row["product_name"],
                "cart_value": row["cart_value"],
                "currency": row["currency"],
                "store_name": row["store_name"],
                "language": row.get("language", "en"),
            }
        }
    )

    # -----------------------------
    # DEMO TRANSCRIPT (simulate speech)
    # Replace later with webhook
    # -----------------------------
    time.sleep(4)

    transcript = (
        "call me after 2 minutes"
        if not is_callback
        else "yes"
    )

    handle_transcript(row, transcript, is_callback)


def initiate_callback_call(row):
    print(f"🔁 Callback triggered for {row['customer_name']}")
    initiate_call(row, is_callback=True)


# -----------------------------
# MAIN
# -----------------------------
for _, row in df.iterrows():
    row["callback_count"] = 0
    initiate_call(row)

print("🟢 Scheduler running...")

try:
    while True:
        time.sleep(5)
except KeyboardInterrupt:
    scheduler.shutdown()
    print("🛑 Scheduler stopped")
