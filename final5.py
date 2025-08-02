import streamlit as st
import os
import uuid
import certifi
from ibm_watson import TextToSpeechV1, SpeechToTextV1
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

# ------------------- CREDENTIALS -------------------
IBM_STT_API_KEY = "F9I9N5_Ey9GRV9o1xIIz5qkBMGLHbiGgf-OwZbzpS6lf"
IBM_STT_URL = "https://api.au-syd.speech-to-text.watson.cloud.ibm.com/instances/ffc2d145-f718-44bd-8697-710b4901e7fd"

IBM_TTS_API_KEY = "3kHtu6vCb4jnhJ-u5I6MUTzuELA7abkLyrwEaphX5UZ9"
IBM_TTS_URL = "https://api.au-syd.text-to-speech.watson.cloud.ibm.com/instances/86af4c68-57e5-475c-a293-0c563f2e5610"

# ------------------- INITIALIZE CLIENTS -------------------
# STT
stt_auth = IAMAuthenticator("F9I9N5_Ey9GRV9o1xIIz5qkBMGLHbiGgf-OwZbzpS6lf")
speech_to_text = SpeechToTextV1(authenticator=stt_auth)
speech_to_text.set_service_url("https://api.au-syd.speech-to-text.watson.cloud.ibm.com/instances/ffc2d145-f718-44bd-8697-710b4901e7fd")
speech_to_text.set_http_config({'verify': certifi.where()})  # ✅ SSL Fix

# TTS
tts_auth = IAMAuthenticator("3kHtu6vCb4jnhJ-u5I6MUTzuELA7abkLyrwEaphX5UZ9")
text_to_speech = TextToSpeechV1(authenticator=tts_auth)
text_to_speech.set_service_url("https://api.au-syd.text-to-speech.watson.cloud.ibm.com/instances/86af4c68-57e5-475c-a293-0c563f2e5610")
text_to_speech.set_http_config({'verify': certifi.where()})

# ------------------- TONE REWRITER -------------------
def rewrite_text_with_tone(text, tone):
    if tone == "Neutral":
        return text
    elif tone == "Suspenseful":
        return f"Suddenly, {text.lower().capitalize()}... What happened next was beyond imagination."
    elif tone == "Inspiring":
        return f"{text}\n\nRemember, no dream is too big, and no challenge too great."
    return text

# ------------------- UI -------------------
st.set_page_config(page_title="EchoVerse - Voice Studio", layout="centered")
st.title("🎙 EchoVerse - Voice Studio")

# Sidebar for feature selection
feature = st.sidebar.radio("Choose Feature", ["📝 Text to Speech", "🎧 Voice to Voice Modifier"])

# ------------------- VOICE OPTIONS -------------------
voice_options = {
    "Allison (US Female)": "en-US_AllisonV3Voice",
    "Michael (US Male)": "en-US_MichaelV3Voice",
    "Olivia (US Female)": "en-US_OliviaV3Voice",
    "None (Default Watson Voice)": "en-US_MichaelV3Voice"
}

# ------------------- FEATURE 1: Text to Speech -------------------
if feature == "📝 Text to Speech":
    st.header("📝 Convert Text to Speech with Tone and Voice")

    text_input = st.text_area("Enter your text here")
    uploaded_txt = st.file_uploader("Or upload a .txt file", type=["txt"])
    if uploaded_txt:
        text_input = uploaded_txt.read().decode("utf-8")
        st.success("Text file uploaded successfully.")

    tone = st.selectbox("Select Tone", ["Neutral", "Suspenseful", "Inspiring"])
    voice = st.selectbox("Select Voice", list(voice_options.keys()))
    voice_id = voice_options[voice]

    if st.button("🎤 Generate Audio"):
        if not text_input.strip():
            st.warning("Please enter or upload some text.")
        else:
            rewritten = rewrite_text_with_tone(text_input.strip(), tone)
            try:
                response = text_to_speech.synthesize(
                    text=rewritten,
                    voice=voice_id,
                    accept='audio/mp3'
                ).get_result()

                audio_path = f"tts_output_{uuid.uuid4().hex}.mp3"
                with open(audio_path, "wb") as f:
                    f.write(response.content)

                st.subheader("🔊 Audio Output")
                st.audio(audio_path, format="audio/mp3")
                st.download_button("⬇ Download Audio", open(audio_path, "rb"),
                                   file_name="text_to_speech.mp3", mime="audio/mp3")
            except Exception as e:
                st.error(f"Error generating audio: {e}")

# ------------------- FEATURE 2: Voice to Voice Tone Modifier -------------------

# ------------------- FEATURE 2: Voice to Voice Tone Modifier -------------------
else:
    st.header("🎧 Modify Uploaded Voice or Use It for New Text")

    uploaded_audio = st.file_uploader("Upload an MP3 or WAV audio file", type=["mp3", "wav"])
    use_uploaded_voice_for_new_text = st.checkbox("🗣 Use uploaded voice’s tone to say new custom text")

    tone = st.selectbox("Choose Tone", ["Neutral", "Suspenseful", "Inspiring"])
    voice = st.selectbox("Choose New Voice (simulated)", list(voice_options.keys()))
    voice_id = voice_options[voice]

    new_text = ""
    if use_uploaded_voice_for_new_text:
        new_text = st.text_area("Enter custom text to be spoken using the uploaded voice style")

    if st.button("🔁 Process"):
        if not uploaded_audio:
            st.warning("Please upload an audio file.")
            st.stop()

        ext = uploaded_audio.name.split(".")[-1]
        audio_bytes = uploaded_audio.read()

        # Transcribe uploaded voice
        with st.spinner("🔍 Transcribing uploaded voice..."):
            try:
                result = speech_to_text.recognize(
                    audio=audio_bytes,
                    content_type=f"audio/{ext}",
                    model="en-US_BroadbandModel"
                ).get_result()

                transcripts = [r["alternatives"][0]["transcript"].strip() for r in result["results"]]
                original_text = " ".join(transcripts)

                if not original_text:
                    st.warning("Transcription failed or no speech detected.")
                    st.stop()

            except Exception as e:
                st.error(f"Speech-to-text error: {e}")
                st.stop()

        # Use new custom text (or rewritten original)
        if use_uploaded_voice_for_new_text and new_text.strip():
            rewritten = rewrite_text_with_tone(new_text.strip(), tone)
        else:
            rewritten = rewrite_text_with_tone(original_text, tone)

        with st.spinner("🛠 Synthesizing new audio..."):
            try:
                response = text_to_speech.synthesize(
                    text=rewritten,
                    voice=voice_id,
                    accept='audio/mp3'
                ).get_result()

                audio_path = f"v2v_output_{uuid.uuid4().hex}.mp3"
                with open(audio_path, "wb") as f:
                    f.write(response.content)

                st.subheader("📄 Transcription & Rewritten Text")
                col1, col2 = st.columns(2)
                with col1:
                    st.text_area("Original Transcript", original_text, height=150, disabled=True)
                with col2:
                    st.text_area("Final Spoken Text", rewritten, height=150, disabled=True)

                st.subheader("🔊 Synthesized Audio Output")
                st.audio(audio_path, format="audio/mp3")
                st.download_button("⬇ Download Audio", open(audio_path, "rb"),
                                   file_name="voice_modified_output.mp3", mime="audio/mp3")

            except Exception as e:
                st.error(f"Text-to-speech error: {e}")
