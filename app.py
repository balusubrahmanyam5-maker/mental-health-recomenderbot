# app.py
import streamlit as st
import google.generativeai as genai
from datetime import datetime

# -----------------------------
# Page setup
# -----------------------------
st.set_page_config(
    page_title="🌿 Personalized Mental Health Recommender",
    page_icon="🌿",
    layout="centered"
)

st.title("🌿 Personalized Mental Health Recommender")
st.caption("Friendly support and practical tips. Educational only — not medical advice.")

# -----------------------------
# API Key (robust: secrets.toml OR sidebar input)
# -----------------------------
default_key = ""
try:
    # Use .get so it won't crash if missing
    default_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    default_key = ""

with st.sidebar:
    st.subheader("🔧 Setup")
    api_key = st.text_input("Gemini API Key", value=default_key, type="password", help="Paste key from Google AI Studio")
    model_name = st.selectbox("Model", ["gemini-1.5-flash", "gemini-1.5-pro"], index=0)
    if st.button("🧹 Reset Session"):
        st.session_state.clear()
        st.experimental_rerun()

# -----------------------------
# Safety: simple crisis guard
# -----------------------------
CRISIS_TERMS = [
    "suicide", "kill myself", "end my life", "self harm", "hurt myself",
    "i want to die", "no reason to live", "hopeless"
]

CRISIS_MSG = (
    "⚠️ **If you’re in crisis or thinking about self-harm:**\n"
    "- Please reach out to a trusted person nearby.\n"
    "- Contact local emergency services or a professional helpline immediately.\n"
    "- You matter, and help is available right now.\n"
)

# -----------------------------
# Rule-based fallback (always works)
# -----------------------------
def rule_based_recommender(mood:str, stress:int, sleep:int, activity:str, notes:str):
    tips = []
    mood_l = mood.lower()
    notes_l = (notes or "").lower()

    # Mood
    if mood_l in ["sad", "anxious", "stressed"]:
        tips.append("Try 5 minutes of slow breathing: inhale 4s, hold 4s, exhale 6s (×5).")
    if mood_l == "sad":
        tips.append("Write 3 worries and 3 facts that are still okay today (mini-journal).")
    if mood_l == "anxious":
        tips.append("Use 5-4-3-2-1 grounding (see, feel, hear, smell, taste).")
    if mood_l == "stressed":
        tips.append("Do a 10-minute walk or light stretching; step away from screens.")

    # Stress
    if stress >= 7:
        tips.append("Set a 25-minute focus block + 5-minute break (Pomodoro).")
    elif stress <= 3:
        tips.append("Great job staying balanced — keep your routine steady!")

    # Sleep
    if sleep < 6:
        tips.append("Aim for 7–8 hours tonight; dim lights and avoid screens 30 min before bed.")
    else:
        tips.append("Nice sleep duration — try to keep timing consistent.")

    # Activity
    if activity == "Low":
        tips.append("Take a 15-minute walk or mobility routine to refresh your mind.")
    elif activity == "High":
        tips.append("Balance activity with a brief wind-down: breathing + hydration.")

    # Notes-driven nudge
    if "work" in notes_l or "study" in notes_l:
        tips.append("Micro-breaks: every hour, 2 minutes off-screen + shoulder rolls.")
    if "screen" in notes_l or "phone" in notes_l:
        tips.append("Try app timers for social media and bedtime screen curfew.")

    # Deduplicate while keeping order
    seen = set()
    out = []
    for t in tips:
        if t not in seen:
            out.append(t); seen.add(t)
    return out or ["Stay hydrated, step outside for fresh air, and message someone you trust."]

# -----------------------------
# Gemini LLM helper
# -----------------------------
def ai_recommender(api_key:str, model_name:str, mood:str, stress:int, sleep:int, activity:str, notes:str):
    if not api_key:
        return "No API key provided — showing rule-based tips only."

    # Crisis check on free text
    text = " ".join([mood, str(stress), str(sleep), activity, notes or ""]).lower()
    if any(term in text for term in CRISIS_TERMS):
        return CRISIS_MSG

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(model_name)
        persona = (
            "You are a supportive, non-clinical mental-health assistant. "
            "Be warm, brief, and practical. Do not diagnose. Offer 3–5 concrete, safe, small steps. "
            "Acknowledge feelings, avoid medical claims, and suggest seeking professional help if patterns persist."
        )
        prompt = (
            f"{persona}\n\n"
            f"User snapshot:\n"
            f"- Mood: {mood}\n- Stress (0–10): {stress}\n- Sleep (hrs): {sleep}\n"
            f"- Activity: {activity}\n- Notes: {notes}\n\n"
            "Return:\n"
            "1) One-line validation.\n"
            "2) 3–5 bullet recommendations (actionable, 1–2 sentences each).\n"
            "3) A gentle next step if this persists.\n"
        )
        resp = model.generate_content(prompt)
        return resp.text or "AI returned no text. Please try again."
    except Exception as e:
        return f"(AI error fallback) {e}"

# -----------------------------
# UI
# -----------------------------
st.subheader("Quick Check-in")
col1, col2 = st.columns(2)
with col1:
    mood = st.selectbox("Current mood", ["Happy", "Neutral", "Sad", "Anxious", "Stressed"], index=1)
    activity = st.selectbox("Activity level today", ["Low", "Medium", "High"], index=1)
with col2:
    stress = st.slider("Stress (0 = none, 10 = extreme)", 0, 10, 5)
    sleep = st.number_input("Sleep last night (hours)", 0, 24, 7)

notes = st.text_area("Anything else to add? (habits, screens, deadlines, social)", height=80, placeholder="e.g., late study, phone at night, exam week...")

if st.button("💡 Get Personalized Recommendations"):
    # Crisis check
    everything = " ".join([mood, str(stress), str(sleep), activity, notes or ""]).lower()
    if any(t in everything for t in CRISIS_TERMS):
        st.error(CRISIS_MSG)
    # Rule-based first (always visible)
    rb = rule_based_recommender(mood, stress, sleep, activity, notes)
    st.markdown("### ✅ Rule-based Tips (instant)")
    for tip in rb:
        st.write(f"- {tip}")

    # AI (if key present)
    st.markdown("### 🤖 Gemini-Powered Suggestions")
    with st.spinner("Thinking…"):
        ai_text = ai_recommender(api_key, model_name, mood, stress, sleep, activity, notes)
    st.write(ai_text)

st.markdown("---")
st.caption("Privacy-aware demo: input stays local to the session. For emergencies, contact local services immediately.")
