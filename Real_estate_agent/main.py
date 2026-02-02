# main.py
from agent import RealEstateAgent
from zoom_integration import real_time_monitor

agent = RealEstateAgent()

# Offline analysis (past data)
with open("meeting1.txt", "r") as f:
    transcript = f.read()
analysis = agent.analyze_transcript(transcript, client_type="buyer")
print(analysis)

# Real-time during Zoom (replace with your meeting ID)
# real_time_monitor("your_zoom_meeting_id_here", agent)