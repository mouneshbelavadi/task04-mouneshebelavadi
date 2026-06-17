from pathlib import Path
import os
import shutil
import imageio_ffmpeg
import whisper
from utils.video_utils import extract_audio

# Whisper specifically looks for a file named exactly "ffmpeg.exe"
# Since imageio_ffmpeg downloads it with a different name (e.g. ffmpeg-win64-v...exe),
# we will just copy it locally to "ffmpeg.exe" and add it to PATH.
ffmpeg_binary = imageio_ffmpeg.get_ffmpeg_exe()
local_ffmpeg = Path(os.getcwd()) / "ffmpeg.exe"
if not local_ffmpeg.exists():
    shutil.copy(ffmpeg_binary, local_ffmpeg)
os.environ["PATH"] += os.pathsep + os.getcwd()

def transcribe_audio(video_path: Path, from_lang: str, to_lang: str) -> list[dict]:
    """
    Extracts audio from a video and transcribes it locally using OpenAI's Whisper model.
    Returns a list of segment dictionaries: [{id, start, end, text}].
    """
    if not video_path.exists():
        raise FileNotFoundError(f"Input video file not found: {video_path}")

    # Temporary path for extracted audio
    temp_audio_path = video_path.parent / f"temp_audio_{video_path.stem}.wav"

    try:
        # Extract audio using moviepy
        extract_audio(video_path, temp_audio_path)

        # Load local whisper model (base is fast and works well for general transcription)
        print("    Loading local whisper model (base)...")
        model = whisper.load_model("base")
        
        # Map frontend names to whisper language codes if needed
        lang_map = {
            "English": "en",
            "Hindi": "hi",
            "Kannada": "kn",
            "Telugu": "te"
        }
        
        options = {}
        if from_lang != "Auto Detect" and from_lang in lang_map:
            options["language"] = lang_map[from_lang]
            
        if to_lang == "English":
            print(f"    Transcribing and translating audio to English...")
            options["task"] = "translate"
            result = model.transcribe(str(temp_audio_path), **options)
        else:
            print(f"    Transcribing audio in original language...")
            result = model.transcribe(str(temp_audio_path), **options)

        # Format output
        segments = []
        for seg in result["segments"]:
            segments.append({
                "id": seg["id"],
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip()
            })
            
        if to_lang != "English" and to_lang != "None":
            print(f"    Translating transcript to {to_lang} via LLM...")
            from utils.translate_utils import translate_transcript
            segments = translate_transcript(segments, to_lang)
            
        return segments

    except Exception as e:
        raise RuntimeError(f"Transcription failed: {e}")
    finally:
        # Clean up temporary audio file
        if temp_audio_path.exists():
            temp_audio_path.unlink()
