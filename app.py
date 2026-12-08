import streamlit as st
import tempfile
import subprocess
import os
from faster_whisper import WhisperModel
# ==========================
# PAGE SETTINGS
# ==========================
st.set_page_config(
   page_title="LinguaFlow AI",
   page_icon="🎬",
   layout="wide"
)
st.title("🎬 LinguaFlow")
st.subheader("Watch. Listen. Understand.")
st.write("Turn any video into a language-learning experience.")
# ==========================
# LOAD AI MODEL
# ==========================
@st.cache_resource
def load_model():
   return WhisperModel(
       "base",
       device="cpu",
       compute_type="int8"
   )
# ==========================
# AUDIO EXTRACTION
# ==========================
def extract_audio(video_path, audio_path):
   command = [
       "ffmpeg",
       "-y",
       "-i", video_path,
       "-vn",
       "-ac", "1",
       "-ar", "16000",
       audio_path
   ]
   subprocess.run(
       command,
       check=True,
       capture_output=True
   )
# ==========================
# SPEECH RECOGNITION
# ==========================
def generate_subtitles(audio_path, language):
   model = load_model()
   segments, info = model.transcribe(
       audio_path,
       language=language,
       beam_size=5,
       vad_filter=True
   )
   subtitles = []
   for segment in segments:
       subtitles.append({
           "start": segment.start,
           "end": segment.end,
           "text": segment.text.strip()
       })
   return subtitles
# ==========================
# TIME FORMAT
# ==========================
def format_time(seconds):
   minutes = int(seconds // 60)
   seconds = int(seconds % 60)
   return f"{minutes:02d}:{seconds:02d}"
# ==========================
# SRT GENERATOR
# ==========================
def timestamp(seconds):
   hours = int(seconds // 3600)
   minutes = int((seconds % 3600) // 60)
   secs = int(seconds % 60)
   ms = int((seconds % 1) * 1000)
   return (
       f"{hours:02}:"
       f"{minutes:02}:"
       f"{secs:02},"
       f"{ms:03}"
   )

def make_srt(subtitles):
   result = []
   for index, item in enumerate(subtitles, 1):
       result.append(
           f"{index}\n"
           f"{timestamp(item['start'])} --> "
           f"{timestamp(item['end'])}\n"
           f"{item['text']}\n"
       )
   return "\n".join(result)
# ==========================
# VIDEO UPLOAD
# ==========================
st.divider()
st.header("1. Upload your video")
video = st.file_uploader(
   "Choose a video file",
   type=["mp4", "mov", "mkv", "avi"]
)
language_options = {
   "Auto detect": None,
   "Japanese": "ja",
   "English": "en",
   "Korean": "ko",
   "Chinese": "zh",
   "French": "fr",
   "German": "de",
   "Spanish": "es"
}
st.header("2. Select spoken language")
language_name = st.selectbox(
   "What language is spoken in your video?",
   list(language_options.keys())
)
language = language_options[language_name]
# ==========================
# PROCESS VIDEO
# ==========================
if video is not None:
   st.video(video)
   if st.button("Generate subtitles", type="primary"):
       try:
           with tempfile.TemporaryDirectory() as folder:
               video_path = os.path.join(
                   folder, "input_video.mp4"
               )
               audio_path = os.path.join(
                   folder, "audio.wav"
               )
               with open(video_path, "wb") as file:
                   file.write(video.getbuffer())
               with st.spinner("Extracting audio..."):
                   extract_audio(video_path, audio_path)
               with st.spinner(
                   "AI is listening to your video..."
               ):
                   subtitles = generate_subtitles(
                       audio_path,
                       language
                   )
               st.session_state["subtitles"] = subtitles
               st.session_state["video_name"] = video.name
           st.success("Subtitles generated successfully!")
       except FileNotFoundError:
           st.error(
               "FFmpeg not found. Check your installation."
           )
       except subprocess.CalledProcessError as error:
           st.error(
               "Could not extract audio from this video."
           )
           st.code(
               error.stderr.decode(errors="replace")
           )
       except Exception as error:
           st.error(f"Error: {error}")
# ==========================
# DISPLAY SUBTITLES
# ==========================
if "subtitles" in st.session_state:
   subtitles = st.session_state["subtitles"]
   st.divider()
   st.header("3. Extracted subtitles")
   search = st.text_input(
       "Search subtitles",
       placeholder="Search for a word or sentence..."
   )
   for item in subtitles:
       if search.lower() in item["text"].lower():
           with st.container(border=True):
               st.caption(
                   f"⏱ {format_time(item['start'])}"
                   f" - {format_time(item['end'])}"
               )
               st.markdown(f"### {item['text']}")
   st.write(f"Total sentences: {len(subtitles)}")
   srt_content = make_srt(subtitles)
   st.download_button(
       "Download subtitles (.srt)",
       data=srt_content,
       file_name="linguaflow_subtitles.srt",
       mime="text/plain"
   )
   if st.button("Clear subtitles"):
       del st.session_state["subtitles"]
       st.rerun()
st.divider()
st.caption("LinguaFlow AI | Powered by Python + Whisper")