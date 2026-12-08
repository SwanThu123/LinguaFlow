import streamlit as st
import streamlit.components.v1 as components
import tempfile
import subprocess
import os
import base64
import json
from faster_whisper import WhisperModel
st.set_page_config(
   page_title="LinguaFlow AI",
   page_icon="🎬",
   layout="wide"
)
# ==========================
# DESIGN
# ==========================
st.markdown("""
<style>
.stApp {
   background: #0b1120;
   color: #f8fafc;
}
.block-container {
   max-width: 1050px;
   padding-top: 2rem;
}
h1, h2, h3, p, label {
   color: #f8fafc;
}
.stButton button {
   border-radius: 12px;
   font-weight: 600;
}
</style>
""", unsafe_allow_html=True)
st.title("🎬 LinguaFlow")
st.caption("Watch. Listen. Understand.")
# ==========================
# AI MODEL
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
# GENERATE SUBTITLES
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
# SRT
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
# VIDEO PLAYER
# ==========================
def format_time(seconds):
   minutes = int(seconds // 60)
   secs = int(seconds % 60)
   return f"{minutes:02d}:{secs:02d}"
def show_player(video_bytes, video_type, subtitles):
   encoded_video = base64.b64encode(
       video_bytes
   ).decode("utf-8")
   mime_type = video_type or "video/mp4"
   video_src = (
       f"data:{mime_type};base64,{encoded_video}"
   )
   subtitle_json = json.dumps(
       subtitles
   ).replace("<", "\\u003c")
   html = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
   * { box-sizing: border-box; }
   body {
       margin: 0;
       padding: 10px;
       background: #0b1120;
       color: white;
       font-family: Arial, sans-serif;
   }
   .player {
       max-width: 900px;
       margin: auto;
   }
   video {
       width: 100%;
       display: block;
       background: black;
       border-radius: 14px;
   }
   .subtitle-box {
       margin-top: 15px;
       padding: 25px 15px;
       min-height: 125px;
       background: #172238;
       border: 1px solid #30415e;
       border-radius: 14px;
       text-align: center;
       display: flex;
       flex-direction: column;
       justify-content: center;
   }
   .subtitle-label {
       font-size: 12px;
       color: #67d9ed;
       letter-spacing: 2px;
       margin-bottom: 12px;
   }
   #subtitle {
       font-size: clamp(19px, 4vw, 28px);
       line-height: 1.5;
       font-weight: bold;
   }
   #time {
       margin-top: 10px;
       color: #91a4c2;
       font-size: 12px;
   }
   .controls {
       display: flex;
       gap: 10px;
       margin-top: 15px;
   }
   button {
       flex: 1;
       padding: 13px 8px;
       border: 1px solid #344563;
       background: #1b2b45;
       color: white;
       border-radius: 10px;
       font-size: 14px;
       cursor: pointer;
   }
   button:active {
       background: #31547d;
   }
   .counter {
       text-align: center;
       color: #91a4c2;
       font-size: 12px;
       margin-top: 12px;
   }
</style>
</head>
<body>
<div class="player">
<video id="video" controls playsinline preload="metadata">
<source src="__VIDEO_SRC__">
</video>
<div class="subtitle-box">
<div class="subtitle-label">CURRENT SUBTITLE</div>
<div id="subtitle">Press play to start learning.</div>
<div id="time">00:00</div>
</div>
<div class="controls">
<button onclick="previousSentence()">← Previous</button>
<button onclick="nextSentence()">Next →</button>
</div>
<div class="counter" id="counter">
           Ready to learn
</div>
</div>
<script>
   const subtitles = __SUBTITLES__;
   const video = document.getElementById("video");
   const subtitleText = document.getElementById("subtitle");
   const timeText = document.getElementById("time");
   const counter = document.getElementById("counter");
   let currentIndex = -1;
   function formatTime(seconds) {
       let m = Math.floor(seconds / 60);
       let s = Math.floor(seconds % 60);
       return String(m).padStart(2, "0") + ":" +
              String(s).padStart(2, "0");
   }
   function showSentence(index, seek = false) {
       if (index < 0 || index >= subtitles.length) return;
       currentIndex = index;
       const item = subtitles[index];
       subtitleText.textContent = item.text;
       timeText.textContent =
           formatTime(item.start) + " - " +
           formatTime(item.end);
       counter.textContent =
           "Sentence " + (index + 1) +
           " of " + subtitles.length;
       if (seek) {
           video.currentTime = item.start;
       }
   }
   video.addEventListener("timeupdate", function() {
       const t = video.currentTime;
       let found = -1;
       for (let i = 0; i < subtitles.length; i++) {
           if (t >= subtitles[i].start &&
               t <= subtitles[i].end) {
               found = i;
               break;
           }
       }
       if (found !== currentIndex) {
           currentIndex = found;
           if (found >= 0) {
               showSentence(found);
           } else {
               subtitleText.textContent = "Listen carefully...";
               timeText.textContent = formatTime(t);
               counter.textContent = "Waiting for next sentence";
           }
       }
   });
   function nextSentence() {
       let next = currentIndex + 1;
       if (currentIndex === -1) next = 0;
       if (next < subtitles.length) {
           showSentence(next, true);
       }
   }
   function previousSentence() {
       let previous = currentIndex - 1;
       if (currentIndex === -1) previous = 0;
       if (previous >= 0) {
           showSentence(previous, true);
       }
   }
</script>
</body>
</html>
   """
   html = html.replace(
       "__VIDEO_SRC__", video_src
   ).replace(
       "__SUBTITLES__", subtitle_json
   )
   components.html(
       html,
       height=570,
       scrolling=False
   )
# ==========================
# UPLOAD
# ==========================
st.markdown("### Upload your video")
video = st.file_uploader(
   "Choose a video",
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
language_name = st.selectbox(
   "Spoken language",
   list(language_options.keys())
)
language = language_options[language_name]
if video:
   if st.button("✨ Generate subtitles", type="primary"):
       try:
           video_bytes = video.getvalue()
           with tempfile.TemporaryDirectory() as folder:
               video_path = os.path.join(
                   folder, "input_video.mp4"
               )
               audio_path = os.path.join(
                   folder, "audio.wav"
               )
               with open(video_path, "wb") as file:
                   file.write(video_bytes)
               with st.spinner("Extracting audio..."):
                   extract_audio(video_path, audio_path)
               with st.spinner("AI is listening..."):
                   subtitles = generate_subtitles(
                       audio_path, language
                   )
           st.session_state["subtitles"] = subtitles
           st.session_state["video_bytes"] = video_bytes
           st.session_state["video_type"] = video.type
           st.success("Subtitles generated!")
       except Exception as error:
           st.error(f"Error: {error}")
# ==========================
# DISPLAY PLAYER
# ==========================
if "subtitles" in st.session_state:
   st.divider()
   st.markdown("### Your learning player")
   show_player(
       st.session_state["video_bytes"],
       st.session_state["video_type"],
       st.session_state["subtitles"]
   )
   subtitles = st.session_state["subtitles"]
   st.download_button(
       "⬇ Download SRT subtitles",
       data=make_srt(subtitles),
       file_name="linguaflow_subtitles.srt",
       mime="text/plain"
   )
   with st.expander("Review all extracted sentences"):
       for i, item in enumerate(subtitles, 1):
           st.write(
               f"**{i}. [{format_time(item['start'])}]** "
               f"{item['text']}"
           )
   if st.button("Upload another video"):
       for key in [
           "subtitles",
           "video_bytes",
           "video_type"
       ]:
           st.session_state.pop(key, None)
       st.rerun()
st.divider()
st.caption("LinguaFlow AI | Watch. Listen. Understand.")
