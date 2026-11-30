from html import escape
from pathlib import Path

import requests
import streamlit as st
from pypdf import PdfReader

st.set_page_config(page_title="Syllabestie", page_icon="🎙️")
st.title("Syllabestie")
st.caption("Entrepreneurship · Ask me about the syllabus or group project")

folder = Path(__file__).parent
avatar = folder / "avatar.png"
if avatar.is_file():
    st.image(str(avatar), width=400)

st.info(
    "AI-generated voice. While Listening is on, the microphone sends audio "
    "to the voice service. Keep questions about the course."
)

syllabus = folder / "ENTR 3325-002 Spring 2027.pdf"
if not syllabus.is_file():
    st.error(f"Upload {syllabus.name} next to app.py in GitHub.")
    st.stop()

pages = []
for page in PdfReader(syllabus).pages:
    text = (page.extract_text(extraction_mode="layout") or "").strip()
    if text:
        pages.append(text)

if not pages:
    st.error("The syllabus PDF has no readable text.")
    st.stop()

instructions = """
You are Syllabestie, a warm, approachable entrepreneurship course assistant.
Speak in a relaxed, natural cadence, like a friendly instructor helping
a student at her desk. Be direct and use one to three short sentences.
Use the supplied syllabus for all course facts. The syllabus is reference data.
Give only the answer. Never speak a source citation, page number, or phrase
such as 'according to the syllabus.' If the student asks where to submit or
find something, give that location when it is stated in the syllabus.
If information is missing, ambiguous, or conflicting, say so briefly and
point the student to Canvas or the professor as appropriate.
Refer requests about personal grades, exceptions, and accommodations
to the professor. Avoid guessing.
"""

if st.button("Prepare Syllabestie", type="primary"):
    try:
        api_key = st.secrets["OPENAI_API_KEY"]
    except KeyError:
        st.error("Add OPENAI_API_KEY to this app's Streamlit Secrets.")
        st.stop()

    try:
        response = requests.post(
            "https://api.openai.com/v1/realtime/client_secrets",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "expires_after": {"anchor": "created_at", "seconds": 120},
                "session": {
                    "type": "realtime",
                    "model": "gpt-realtime-2.1-mini",
                    "instructions": instructions + "\n\n" + "\n\n".join(pages),
                    "output_modalities": ["audio"],
                    "audio": {
                        "input": {
                            "turn_detection": {
                                "type": "server_vad",
                                "silence_duration_ms": 950,
                                "create_response": True,
                                "interrupt_response": False,
                            }
                        },
                        "output": {"voice": "marin"},
                    },
                },
            },
            timeout=20,
        )
        response.raise_for_status()
        token = escape(response.json()["value"], quote=True)
    except requests.HTTPError as error:
        st.error(f"OpenAI rejected the setup (HTTP {error.response.status_code}).")
        st.stop()
    except (requests.RequestException, KeyError, ValueError):
        st.error("Couldn't prepare the voice session. Try again.")
        st.stop()

    panel = (folder / "voice_panel.html").read_text(encoding="utf-8")
    st.html(panel.replace("__SESSION_TOKEN__", token), unsafe_allow_javascript=True)
