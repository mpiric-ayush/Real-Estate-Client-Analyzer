# app.py
import streamlit as st
import json
from agent import RealEstateAgent
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Real Estate Client Analyzer", layout="wide")

st.title("🏠 Real Estate Client Scam & Mistake Analyzer")
st.markdown("Upload meeting transcript → get red flags, authenticity score & suggestions")

# Initialize agent once
@st.cache_resource
def get_agent():
    return RealEstateAgent()

agent = get_agent()

# Client type selector
client_type = st.radio("Client type", ["Buyer", "Seller"], horizontal=True)

# File uploader
uploaded_file = st.file_uploader("Upload transcript (.txt)", type=["txt"])

if uploaded_file is not None:
    # Read the file
    try:
        transcript = uploaded_file.getvalue().decode("utf-8")
    except Exception as e:
        st.error(f"Failed to read file: {e}")
        st.stop()

    with st.spinner("Analyzing transcript..."):
        try:
            # Get raw response from agent (most likely a string containing JSON)
            raw_result = agent.analyze_transcript(transcript, client_type=client_type.lower())

            # ── IMPORTANT: Convert string → dict ──
            if isinstance(raw_result, str):
                try:
                    result = json.loads(raw_result)
                except json.JSONDecodeError:
                    st.error("AI response is not valid JSON format. Please try again or check agent configuration.")
                    st.stop()
            elif isinstance(raw_result, dict):
                result = raw_result
            else:
                st.error(f"Unexpected response type from agent: {type(raw_result)}")
                st.stop()

            # ── Now safely use the dictionary ──
            st.success("Analysis complete!")

            col1, col2 = st.columns([3, 2])

            with col1:
                st.subheader("Authenticity")
                score = result.get("authenticity_score", 50)
                st.metric("Score", f"{score}%", delta=None)
                st.progress(score / 100)

                is_real = result.get("is_real", False)
                if is_real:
                    st.success("✅ Likely REAL client")
                else:
                    st.error("⚠️ Potential RISK detected")

            with col2:
                st.subheader("Red Flags")
                count = result.get("red_flags_count", 0)
                st.metric("Count", count)

                flags = result.get("red_flags", [])
                if flags:
                    for flag in flags:
                        st.warning(f"• {flag}")
                else:
                    st.info("No red flags detected")

            st.subheader("Agent Mistakes")
            mistakes_count = result.get("mistakes_count", 0)
            st.metric("Count", mistakes_count)

            mistakes = result.get("mistakes", [])
            if mistakes:
                for m in mistakes:
                    st.info(f"• {m}")
            else:
                st.info("No mistakes detected")

            st.subheader("Recommendations")
            suggestions = result.get("suggestions", [])
            if suggestions:
                for sug in suggestions:
                    st.markdown(f"→ {sug}")
            else:
                st.info("No specific recommendations at this time")

        except Exception as e:
            st.error(f"Error during analysis: {str(e)}")
            if "JSON" in str(e) or "get" in str(e):
                st.info("Tip: The AI might not be returning proper JSON. Check your agent's prompt and response parsing.")

else:
    st.info("Please upload a .txt file containing the meeting transcript")