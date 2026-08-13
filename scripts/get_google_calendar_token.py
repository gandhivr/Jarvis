"""
Google Calendar Token Generator for JARVIS
==========================================
BEFORE RUNNING:
1. Download your client_secret.json from Google Cloud Console
2. Place client_secret.json in THIS same folder: d:\\jarvis\\scripts\\
3. Run this script

It will open your browser, ask you to log in to Google,
then print your access token to copy into JARVIS settings.
"""

import os
import sys

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Check if client_secret.json exists
script_dir = os.path.dirname(os.path.abspath(__file__))
secret_file = os.path.join(script_dir, "client_secret.json")

if not os.path.exists(secret_file):
    print("\n[ERROR] client_secret.json not found!")
    print(f"\nPlease place your client_secret.json file here:")
    print(f"   {secret_file}")
    print("\nHow to get it:")
    print("  1. Go to https://console.cloud.google.com")
    print("  2. APIs & Services > Credentials")
    print("  3. Create Credentials > OAuth 2.0 Client ID > Desktop App")
    print("  4. Download the JSON file and rename it to: client_secret.json")
    print("  5. Place it in d:\\jarvis\\scripts\\")
    print("  6. Run this script again\n")
    sys.exit(1)

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    print("\n[ERROR] google-auth-oauthlib not installed.")
    print("Run this command first:")
    print(r"   d:\jarvis\services\api\.venv\Scripts\python.exe -m pip install google-auth-oauthlib")
    sys.exit(1)

print("\n[*] Starting Google Calendar OAuth flow...")
print("    A browser window will open -- log in and allow access.\n")

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

try:
    flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
    creds = flow.run_local_server(port=0)

    print("\n" + "="*60)
    print("[SUCCESS] Your Google Calendar Access Token:")
    print("="*60)
    print(f"\n{creds.token}\n")
    print("="*60)
    print("\n[NEXT STEP] Save this token to JARVIS.")
    print("Open a new PowerShell window and run:\n")
    print(f'$body = \'{{"settings": {{"google_calendar_token": "{creds.token}"}}}}\' ')
    print(f'Invoke-RestMethod -Uri http://localhost:8000/settings -Method Patch -Body $body -ContentType "application/json"')
    print("\nOR just tell JARVIS: 'sync my google calendar' after saving the token.")
    print("\n[NOTE] This token expires in ~1 hour. Re-run this script to refresh it.\n")

except Exception as e:
    print(f"\n[ERROR] {e}")
    print("\nMake sure your client_secret.json is valid and try again.")
    sys.exit(1)
