import streamlit as st
import streamlit.components.v1 as components
import tempfile
import subprocess
import os
import base64
import json
import pandas as pd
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
.stButton button, .stDownloadButton button {
   border-radius: 12px;
   font-weight: 600;
}
div[data-testid="stDataFrame"], div[data-testid="stDataEditor"] {
   border: 1px solid #30415e;
   border-radius: 10px;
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
   return WhisperModel("base", device="cpu", compute_type="int8")

# ==========================
# AUDIO EXTRACTION
# ==========================
def extract_audio(video_path, audio_path):
   command = [
       "ffmpeg", "-y", "-i", video_path,
       "-vn", "-ac", "1", "-ar", "16000",
       audio_path
   ]
   subprocess.run(command, check=True, capture_output=True)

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
           "start": float(segment.start),
           "end": float(segment.end),
           "text": segment.text.strip()
       })
   return subtitles

# ==========================
# TIME / SRT HELPERS
# ==========================
def format_time(seconds):
   seconds = max(0.0, float(seconds))
   minutes = int(seconds // 60)
   secs = int(seconds % 60)
   return f"{minutes:02d}:{secs:02d}"

def timestamp(seconds):
   total_ms = max(0, round(float(seconds) * 1000))
   hours = total_ms // 3_600_000
   minutes = (total_ms % 3_600_000) // 60_000
   secs = (total_ms % 60_000) // 1000
   ms = total_ms % 1000
   return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"

def make_srt(subtitles):
   result = []
   for index, item in enumerate(subtitles, 1):
       result.append(
           f"{index}\n"
           f"{timestamp(item['start'])} --> {timestamp(item['end'])}\n"
           f"{item['text']}\n"
       )
   return "\n".join(result)

# ==========================
# VIDEO PLAYER
# ==========================
def show_player(video_bytes, video_type, subtitles):
   encoded_video = base64.b64encode(video_bytes).decode("utf-8")
   mime_type = video_type or "video/mp4"
   video_src = f"data:{mime_type};base64,{encoded_video}"
   subtitle_json = json.dumps(subtitles, ensure_ascii=False).replace("<", "\\u003c")
   html = r"""
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
   * { box-sizing: border-box; }
   body {
       margin: 0;
       padding: 8px 0;
       background: #0b1120;
       color: white;
       font-family: Arial, sans-serif;
   }
   .player { width: 100%; margin: 0 auto; }
   video {
       width: 100%;
       display: block;
       background: black;
       border-radius: 14px;
   }
   .subtitle-box {
       margin-top: 12px;
       padding: 18px 20px;
       min-height: 105px;
       background: #172238;
       border: 1px solid #30415e;
       border-radius: 14px;
       text-align: left;
   }
   .subtitle-label {
       font-size: 11px;
       color: #67d9ed;
       letter-spacing: 2px;
       margin-bottom: 10px;
   }
   #subtitle {
       font-size: clamp(18px, 3.5vw, 25px);
       line-height: 1.5;
       font-weight: 600;
       white-space: pre-wrap;
       overflow-wrap: anywhere;
   }
   #time {
       margin-top: 8px;
       color: #91a4c2;
       font-size: 12px;
   }
   .controls { display: flex; gap: 10px; margin-top: 12px; }
   button {
       flex: 1;
       padding: 12px 8px;
       border: 1px solid #344563;
       background: #1b2b45;
       color: white;
       border-radius: 10px;
       font-size: 14px;
       cursor: pointer;
   }
   button:active { background: #31547d; }
   .counter {
       text-align: center;
       color: #91a4c2;
       font-size: 12px;
       margin-top: 10px;
   }
</style>
</head>
<body>
<div class="player">
<video id="video" controls playsinline preload="metadata">
<source src="__VIDEO_SRC__">
</video>
<div class="subtitle-box">
<div class="subtitle-label">SUBTITLE — BELOW THE VIDEO</div>
<div id="subtitle">Press play to start learning.</div>
<div id="time">00:00</div>
</div>
<div class="controls">
<button onclick="previousSentence()">← Previous</button>
   <button onclick="nextSentence()">Next →</button>
</div>
<div class="counter" id="counter">Ready to learn</div>
</div>
<script>
   const subtitles = __SUBTITLES__;
   const video = document.getElementById("video");
   const subtitleText = document.getElementById("subtitle");
   const timeText = document.getElementById("time");
   const counter = document.getElementById("counter");
   let currentIndex = -1;
   function formatTime(seconds) {
       const m = Math.floor(seconds / 60);
       const s = Math.floor(seconds % 60);
       return String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
   }
   function showSentence(index, seek = false) {
       if (index < 0 || index >= subtitles.length) return;
       currentIndex = index;
       const item = subtitles[index];
       subtitleText.textContent = item.text;
       timeText.textContent = formatTime(item.start) + " - " + formatTime(item.end);
       counter.textContent = "Sentence " + (index + 1) + " of " + subtitles.length;
       if (seek) {
           video.currentTime = item.start;
           video.play().catch(() => {});
       }
   }
   video.addEventListener("timeupdate", function() {
       const t = video.currentTime;
       let found = -1;
       for (let i = 0; i < subtitles.length; i++) {
           if (t >= subtitles[i].start && t < subtitles[i].end) {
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
       const next = currentIndex < 0 ? 0 : currentIndex + 1;
       if (next < subtitles.length) showSentence(next, true);
   }
   function previousSentence() {
       const previous = currentIndex < 0 ? 0 : currentIndex - 1;
       if (previous >= 0) showSentence(previous, true);
   }
</script>
</body>
</html>
   """
   html = html.replace("__VIDEO_SRC__", video_src).replace("__SUBTITLES__", subtitle_json)
   components.html(html, height=650, scrolling=False)

# ==========================
# EXPORT VIDEO WITH BURNED-IN SUBTITLES
# ==========================
def burn_subtitles_into_video(video_bytes, original_name, subtitles):
   extension = os.path.splitext(original_name or "video.mp4")[1].lower()
   if extension not in [".mp4", ".mov", ".mkv", ".avi"]:
       extension = ".mp4"
   with tempfile.TemporaryDirectory() as folder:
       input_path = os.path.join(folder, "input" + extension)
       srt_path = os.path.join(folder, "edited_subtitles.srt")
       output_path = os.path.join(folder, "linguaflow_subtitled.mp4")
       with open(input_path, "wb") as f:
           f.write(video_bytes)
       with open(srt_path, "w", encoding="utf-8-sig") as f:
           f.write(make_srt(subtitles))
       # Escape the subtitle filename for FFmpeg's subtitles filter.
       escaped_srt = srt_path.replace("\\", "/").replace(":", r"\:")
       escaped_srt = escaped_srt.replace("'", r"\'")
       subtitle_filter = (
           f"subtitles='{escaped_srt}':"
           "force_style='FontSize=22,PrimaryColour=&H00FFFFFF,"
           "OutlineColour=&H00000000,BorderStyle=1,Outline=2,"
           "Shadow=1,Alignment=2,MarginV=28'"
       )
       command = [
           "ffmpeg", "-y",
           "-i", input_path,
           "-vf", subtitle_filter,
           "-map", "0:v:0",
           "-map", "0:a?",
           "-c:v", "libx264",
           "-preset", "veryfast",
           "-crf", "23",
           "-c:a", "aac",
           "-b:a", "192k",
           "-movflags", "+faststart",
           output_path
       ]
       result = subprocess.run(command, capture_output=True, text=True)
       if result.returncode != 0:
           error_detail = result.stderr[-3500:] if result.stderr else "Unknown FFmpeg error"
           raise RuntimeError(error_detail)
       with open(output_path, "rb") as f:
           return f.read()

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
language_name = st.selectbox("Spoken language", list(language_options.keys()))
language = language_options[language_name]
if video:
   if st.button("✨ Generate subtitles", type="primary"):
       try:
           video_bytes = video.getvalue()
           with tempfile.TemporaryDirectory() as folder:
               extension = os.path.splitext(video.name)[1].lower() or ".mp4"
               video_path = os.path.join(folder, "input" + extension)
               audio_path = os.path.join(folder, "audio.wav")
               with open(video_path, "wb") as file:
                   file.write(video_bytes)
               with st.spinner("Extracting audio..."):
                   extract_audio(video_path, audio_path)
               with st.spinner("AI is listening..."):
                   subtitles = generate_subtitles(audio_path, language)
           st.session_state["subtitles"] = subtitles
           st.session_state["video_bytes"] = video_bytes
           st.session_state["video_type"] = video.type
           st.session_state["video_name"] = video.name
           st.success("Subtitles generated!")
       except Exception as error:
           st.error(f"Error: {error}")

# ==========================
# DISPLAY PLAYER + EDITOR
# ==========================
if "subtitles" in st.session_state:
   st.divider()
   st.markdown("### Your learning player")
   show_player(
       st.session_state["video_bytes"],
       st.session_state["video_type"],
       st.session_state["subtitles"]
   )
   st.markdown("### ✏️ Edit your subtitles")
   st.caption("Click a cell in the Text column to correct the words. You can also adjust start and end times.")
   subtitle_df = pd.DataFrame(st.session_state["subtitles"])
   edited_df = st.data_editor(
       subtitle_df,
       key="subtitle_editor",
       use_container_width=True,
       hide_index=True,
       num_rows="dynamic",
       column_config={
           "start": st.column_config.NumberColumn("Start (seconds)", min_value=0.0, format="%.2f"),
           "end": st.column_config.NumberColumn("End (seconds)", min_value=0.0, format="%.2f"),
           "text": st.column_config.TextColumn("Subtitle text", width="large")
       }
   )
   # Save the current editor contents into session state.
   edited_subtitles = []
   for row in edited_df.to_dict(orient="records"):
       try:
           start = float(row["start"])
           end = float(row["end"])
           text_value = str(row["text"]).strip()
           if end <= start:
               st.warning("Each subtitle's end time must be later than its start time. Please correct the highlighted row.")
               continue
           if text_value:
               edited_subtitles.append({
                   "start": start,
                   "end": end,
                   "text": text_value
               })
       except (TypeError, ValueError, KeyError):
           continue
   st.session_state["subtitles"] = edited_subtitles
   st.download_button(
       "⬇ Download edited SRT subtitles",
       data=make_srt(edited_subtitles),
       file_name="linguaflow_edited_subtitles.srt",
       mime="application/x-subrip",
       use_container_width=True
   )
   st.markdown("### 🎞️ Export video with subtitles")
   st.caption("This creates a new MP4 with your edited subtitles permanently visible on the picture. Export time depends on video length.")
   if st.button("Create video with edited subtitles", type="primary", use_container_width=True):
       try:
           with st.spinner("Burning subtitles into your video... Please keep this page open."):
               final_video = burn_subtitles_into_video(
                   st.session_state["video_bytes"],
                   st.session_state.get("video_name", "video.mp4"),
                   edited_subtitles
               )
           st.session_state["final_video"] = final_video
           st.success("Your subtitled video is ready!")
       except Exception as error:
           st.error("Could not export the video. FFmpeg said:")
           st.code(str(error))
   if "final_video" in st.session_state:
       st.download_button(
           "⬇ Download MP4 with edited subtitles",
           data=st.session_state["final_video"],
           file_name="LinguaFlow_edited_subtitles.mp4",
           mime="video/mp4",
           use_container_width=True
       )
   if st.button("Upload another video"):
       for key in [
           "subtitles",
           "video_bytes",
           "video_type",
           "video_name",
           "final_video",
           "subtitle_editor"
       ]:
           st.session_state.pop(key, None)
       st.rerun()
st.divider()
st.caption("LinguaFlow AI | Watch. Listen. Understand.")
