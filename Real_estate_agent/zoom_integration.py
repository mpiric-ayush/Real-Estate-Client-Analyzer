# zoom_integration.py
import requests
import time
import os
from dotenv import load_dotenv

load_dotenv()

# ── New variables (replace JWT with S2S OAuth credentials) ──
ZOOM_ACCOUNT_ID   = os.getenv("ZOOM_ACCOUNT_ID")
ZOOM_CLIENT_ID     = os.getenv("ZOOM_CLIENT_ID")
ZOOM_CLIENT_SECRET = os.getenv("ZOOM_CLIENT_SECRET")

# Cache the token + expiration (global simple cache)
_access_token = None
_token_expires_at = 0


def get_zoom_access_token(force_refresh=False):
    """
    Get fresh Bearer token using Server-to-Server OAuth
    Token lasts ~1 hour
    """
    global _access_token, _token_expires_at

    current_time = time.time()

    if not force_refresh and _access_token and current_time < _token_expires_at:
        return _access_token

    url = f"https://zoom.us/oauth/token?grant_type=account_credentials&account_id={ZOOM_ACCOUNT_ID}"

    response = requests.post(
        url,
        auth=(ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET),
        timeout=10
    )

    if response.status_code != 200:
        print("Error getting Zoom token:", response.text)
        return None

    data = response.json()
    _access_token = data["access_token"]
    _token_expires_at = current_time + data["expires_in"] - 60  # refresh 1 min early

    print("New Zoom access token acquired")
    return _access_token


def get_meeting_transcript(meeting_id):
    """
    Get cloud recording transcript (VTT format) for a finished meeting
    Returns: transcript text or error message
    """
    token = get_zoom_access_token()
    if not token:
        return "Failed to get access token"

    # Step 1: Get list of recordings
    url = f"https://api.zoom.us/v2/meetings/{meeting_id}/recordings"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    response = requests.get(url, headers=headers, timeout=15)

    if response.status_code != 200:
        print("Recordings API error:", response.status_code, response.text)
        return f"API error: {response.status_code}"

    data = response.json()

    # Step 2: Find the transcript file (usually .vtt)
    transcript_url = None
    recording_files = data.get("recording_files", [])

    for file in recording_files:
        if file.get("file_type") == "TRANSCRIPT" and file.get("file_extension") == "VTT":
            transcript_url = file.get("download_url")
            break

    if not transcript_url:
        return "No transcript available yet (processing may take time) or cloud recording/transcription not enabled"

    # Step 3: Download the transcript
    # Important: Zoom requires the access_token even for download URL
    download_url = f"{transcript_url}?access_token={token}"

    try:
        transcript_resp = requests.get(download_url, timeout=20)
        if transcript_resp.status_code == 200:
            return transcript_resp.text
        else:
            print("Download failed:", transcript_resp.status_code)
            return "Failed to download transcript"
    except Exception as e:
        print("Download exception:", str(e))
        return "Error downloading transcript"


def real_time_monitor(meeting_id, agent, interval=30):
    """
    Note: This function name is misleading with current API.
    True real-time transcript is NOT possible with standard REST API.
    This version only works AFTER meeting ends (when recording is processed).
    """
    print("Starting monitor... (only works after meeting + cloud processing)")
    print("True real-time needs Real-Time Media Streams (RTMS) or 3rd party tool")

    while True:
        transcript = get_meeting_transcript(meeting_id)
        if transcript and "No transcript" not in transcript and len(transcript) > 50:
            print("Transcript found! Length:", len(transcript))
            suggestions = agent.get_suggestions_during_meeting(transcript)
            print("\nSuggestions:")
            print(suggestions)
            break  # or continue if you want to monitor multiple times
        else:
            print("Waiting for transcript... (retry in", interval, "seconds)")
        
        time.sleep(interval)