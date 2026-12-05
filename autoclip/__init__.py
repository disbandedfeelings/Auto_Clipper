"""autoclip - turn long videos into vertical, captioned short-form clips.

Pipeline: download (yt-dlp) -> score audio energy -> pick hot windows ->
transcribe (faster-whisper) -> render 9:16 mp4 with burned captions,
optional facecam overlay and hook text.
"""

__version__ = "0.1.0"
