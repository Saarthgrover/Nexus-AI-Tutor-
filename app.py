The reason your code is not compiling is due to several syntax errors caused by how the code was copied and pasted. Specifically:

Leading Dots (...): Your code contains literal ... at the start of many lines. In Python, this is invalid syntax outside of very specific cases. These likely came from a code editor or console preview.

Indentation: Python relies on strict indentation. The dots have ruined the structure of your with blocks and if/else statements.

API Key Handling: On Streamlit Cloud, os.getenv won't work unless you set environment variables manually. It is better to use st.secrets.

🛠️ The Corrected Code
Copy and paste this exact version into your app.py. I have cleaned up the dots, fixed the indentation, and ensured it works with Streamlit's Secret management.

Python

import streamlit as st
from openai import OpenAI
import os
from PyPDF2 import PdfReader
from streamlit_mic_recorder import speech_to_text
import base64

# --- 1. SETUP & CONFIGURATION ---
# Try to get API key from Streamlit Secrets (for Web) or Environment Variable (for Local)
api_key = st.secrets.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

st.set_page_config(page_title="Nexus Pro: AI Tutor", page_icon="🎓", layout="wide")

# --- 2. AUDIO HELPER ---
def speak_text(text):
    """Converts text to speech using OpenAI TTS and returns a base64 string."""
    try:
        response = client.audio.speech.create(
            model="tts-1",
            voice="alloy", 
            input=text
        )
        audio_data = response.content
        b64 = base64.b64encode(audio_data).decode()
        return f'<audio autoplay="true" src="data:audio/mp3;base64,{b64}">'
    except Exception as e:
        return ""

# --- 3. OTHER HELPERS ---
def get_pdf_text(pdf_file):
    text = ""
    pdf_reader = PdfReader(pdf_file)
    for page in pdf_reader.pages:
        page_text = page.extract_text()
        if page_text: 
            text += page_text + "\n"
    return text

# --- 4. STATE MANAGEMENT ---
if "messages" not in st.session_state: 
    st.session_state.messages = []
if "file_context" not in st.session_state: 
    st.session_state.file_context = ""
if "current_quiz" not in st.session_state: 
    st.session_state.current_quiz = ""

# --- 5. SIDEBAR & LOGIC ---
with st.sidebar:
    st.title("⚙️ Control Panel")
    subject = st.selectbox("Select Subject:", ["General", "Math 🧮", "Science 🧬", "History 🏛️", "English 📚"])
    uploaded_file = st.file_uploader("Upload Notes (PDF)", type=['pdf'])
    
    if uploaded_file and not st.session_state.file_context:
        st.session_state.file_context = get_pdf_text(uploaded_file)
        st.success("File Processed!")

    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.session_state.current_quiz = ""
        st.session_state.file_context = ""
        st.rerun()

# Personality Prompt
base_prompt = f"You are Nexus, an AI Tutor specialized in {subject}."
if st.session_state.file_context:
    system_prompt = f"{base_prompt}\n\nContext from student notes: {st.session_state.file_context[:3000]}"
else:
    system_prompt = base_prompt

# --- 6. MAIN INTERFACE ---
st.title(f"🎓 Nexus Pro: {subject} Mode")

# Voice Input (STT)
st.write("### 🎙️ Voice Command")
voice_text = speech_to_text(language='en', start_prompt="Click to Speak 🎤", stop_prompt="Stop Recording 🛑", just_once=True, key='STT')

tab1, tab2 = st.tabs(["💬 Chat Tutor", "📝 Quiz Zone"])

with tab1:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    chat_input = st.chat_input("Ask a question...")
    
    # Priority: if voice is captured, use it. Otherwise use text input.
    final_query = voice_text if voice_text else chat_input

    if final_query:
        st.session_state.messages.append({"role": "user", "content": final_query})
        with st.chat_message("user"):
            st.markdown(final_query)

        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            
            # Stream the text response
            stream = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": system_prompt}] + st.session_state.messages[-5:],
                stream=True,
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    full_response += chunk.choices[0].delta.content
                    message_placeholder.markdown(full_response + "▌")
            
            message_placeholder.markdown(full_response)
            
            # Generate and play Audio (TTS)
            with st.spinner("Nexus is speaking..."):
                audio_html = speak_text(full_response)
                st.components.v1.html(audio_html, height=0)
            
            st.session_state.messages.append({"role": "assistant", "content": full_response})

with tab2:
    st.header("Exam Prep")
    if st.session_state.current_quiz:
        st.markdown(st.session_state.current_quiz)
    else:
        st.write("Upload a PDF and ask the tutor to create a quiz to see it here!")
