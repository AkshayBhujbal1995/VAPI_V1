from supabase import create_client
import os
from dotenv import load_dotenv

# Load the .env file
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

# Debug: make sure they are loaded
print("SUPABASE_URL:", SUPABASE_URL)
print("SUPABASE_KEY length:", len(SUPABASE_KEY))

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Test insert
test_data = {
    "call_id": "test123",
    "assistant_id": "assistant_test",
    "phone_number": "+911234567890",
    "customer_name": "Test",
}

response = supabase.table("call_logs").insert(test_data).execute()
print(response.data)
