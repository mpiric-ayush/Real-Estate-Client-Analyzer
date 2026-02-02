# agent.py
import os
import json
from openai import OpenAI
from dotenv import load_dotenv
from red_flags import BUYER_RED_FLAGS, SELLER_RED_FLAGS, AGENT_MISTAKES

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class RealEstateAgent:
    def __init__(self):
        self.memory = []  # Short-term memory: list of past analyses

    def analyze_transcript(self, transcript, client_type="buyer"):
        """
        Analyzes a meeting transcript and ALWAYS returns a dictionary
        """
        # Step 1: Rule-based keyword scan
        red_flags_list = BUYER_RED_FLAGS if client_type == "buyer" else SELLER_RED_FLAGS
        found_red_flags = [flag for flag in red_flags_list if flag.lower() in transcript.lower()]

        found_mistakes = [
            mistake for mistake in AGENT_MISTAKES 
            if mistake.lower() in transcript.lower()
        ]

        # Step 2: LLM prompt
        prompt = f"""
You are a strict JSON-only real estate scam detector.

Analyze this transcript:

{transcript}

Rules you MUST follow:
- Return **ONLY** valid JSON. No other text.
- Do NOT use markdown, code blocks, explanations, or any text outside the JSON.
- Do NOT add ```json
- Use exactly this structure:

{{
  "is_real": true or false,
  "authenticity_score": integer 0-100,
  "red_flags_count": integer,
  "red_flags": ["flag1", "flag2", ...],
  "mistakes_count": integer,
  "mistakes": ["mistake1", ...],
  "suggestions": ["suggestion1", "suggestion2", ...]
}}

Transcript to analyze:
{transcript}
"""

        try:
            response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "system", "content": prompt}],
        temperature=0.0,           # ← very important: 0 = deterministic
        top_p=1.0,
        max_tokens=600,
        response_format={"type": "json_object"}   # ← forces JSON mode (very helpful!)
            )

            raw_content = response.choices[0].message.content.strip()

            # Try to clean common markdown/escaping issues
            if raw_content.startswith("```json"):
                raw_content = raw_content.split("```json")[1].split("```")[0].strip()
            elif raw_content.startswith("```"):
                raw_content = raw_content.split("```")[1].strip()

            # Parse JSON
            try:
                result_dict = json.loads(raw_content)
            except json.JSONDecodeError:
                # Emergency fallback - better than crashing
                result_dict = {
                    "is_real": False,
                    "authenticity_score": 35,
                    "red_flags_count": 0,
                    "red_flags": ["Could not parse AI response properly"],
                    "mistakes_count": 0,
                    "mistakes": [],
                    "suggestions": [
                        "The analysis system encountered a formatting issue.",
                        "Please try uploading the transcript again.",
                        "If the problem persists, contact support."
                    ]
                }

            # Enrich with rule-based findings (combine rule + LLM intelligence)
            if found_red_flags:
                current_flags = set(result_dict.get("red_flags", []))
                current_flags.update(found_red_flags)
                result_dict["red_flags"] = list(current_flags)
                result_dict["red_flags_count"] = len(result_dict["red_flags"])

            if found_mistakes:
                current_mistakes = set(result_dict.get("mistakes", []))
                current_mistakes.update(found_mistakes)
                result_dict["mistakes"] = list(current_mistakes)
                result_dict["mistakes_count"] = len(result_dict["mistakes"])

            # Save to memory (save the dict, not the raw string)
            self.memory.append({
                "transcript": transcript,
                "analysis": result_dict,
                "client_type": client_type
            })

            return result_dict

        except Exception as e:
            # Ultimate safety net
            error_result = {
                "is_real": False,
                "authenticity_score": 20,
                "red_flags_count": 0,
                "red_flags": ["Critical analysis error occurred"],
                "mistakes_count": 1,
                "mistakes": ["System error during AI processing"],
                "suggestions": [
                    f"Error details: {str(e)}",
                    "Please try again with a shorter/cleaner transcript.",
                    "Contact support if this error repeats."
                ]
            }
            self.memory.append({"transcript": transcript, "analysis": error_result})
            return error_result

    def get_suggestions_during_meeting(self, current_transcript):
        # Combine history + current for better context
        if not self.memory:
            return self.analyze_transcript(current_transcript)

        full_context = "\n\n".join([
            f"Previous transcript {i+1}:\n{m['transcript'][:400]}..." 
            for i, m in enumerate(self.memory[-3:])  # last 3 only to avoid token limit
        ]) + f"\n\nCurrent transcript:\n{current_transcript}"

        return self.analyze_transcript(full_context)