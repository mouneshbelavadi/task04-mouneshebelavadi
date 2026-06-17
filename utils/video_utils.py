from pathlib import Path
from moviepy import VideoFileClip, AudioFileClip

def extract_audio(video_path: Path, temp_audio_path: Path) -> None:
    """Extracts audio from a video/audio file and saves it as a 16kHz mono WAV file."""
    try:
        # Check if the file is an audio file (e.g., mp3) or video
        suffix = video_path.suffix.lower()
        if suffix in ['.mp3', '.wav', '.m4a']:
            clip = AudioFileClip(str(video_path))
        else:
            clip = VideoFileClip(str(video_path))
            if clip.audio is None:
                raise ValueError("Video file has no audio track.")
            clip = clip.audio
            
        # Write audio file
        clip.write_audiofile(
            str(temp_audio_path),
            fps=16000,
            nbytes=2,
            codec='pcm_s16le',
            logger=None
        )
        clip.close()
    except Exception as e:
        raise RuntimeError(f"Failed to extract audio from {video_path}: {e}")

import subprocess
import imageio_ffmpeg

def slice_and_burn_subtitles(video_path: Path, start_time: float, end_time: float, srt_path: Path, output_path: Path) -> None:
    """Slices video and burns subtitles in one fast FFmpeg pass."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    
    # Run from the directory containing the SRT to avoid Windows path escaping nightmares with the subtitles filter
    work_dir = srt_path.parent
    srt_filename = srt_path.name
    
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", str(video_path.absolute()),
        "-ss", str(start_time),
        "-to", str(end_time),
        "-vf", f"subtitles={srt_filename}:force_style='FontSize=24,PrimaryColour=&H00FFFF,Bold=1,MarginV=25'",
        "-c:v", "libx264",
        "-c:a", "aac",
        str(output_path.absolute())
    ]
    
    try:
        subprocess.run(cmd, cwd=str(work_dir), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"FFmpeg subtitle burning failed: {e.stderr.decode('utf-8', errors='ignore')}")
