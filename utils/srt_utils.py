import math
from pathlib import Path

def format_timestamp(seconds: float) -> str:
    """Format seconds into SRT timestamp format (HH:MM:SS,mmm)"""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    msecs = int((seconds - math.floor(seconds)) * 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{msecs:03d}"

def generate_srt(transcript_segments: list[dict], clip_start: float, clip_end: float, output_path: Path):
    """
    Creates an SRT file for the specified clip duration.
    Adjusts the timestamps to start at 00:00:00.
    """
    srt_content = ""
    counter = 1
    
    for seg in transcript_segments:
        seg_start = seg['start']
        seg_end = seg['end']
        
        # Check if the segment overlaps with our clip window
        if seg_end > clip_start and seg_start < clip_end:
            # Adjust times relative to the clip start
            rel_start = max(0.0, seg_start - clip_start)
            rel_end = min(clip_end - clip_start, seg_end - clip_start)
            
            # Format times
            start_str = format_timestamp(rel_start)
            end_str = format_timestamp(rel_end)
            
            srt_content += f"{counter}\n"
            srt_content += f"{start_str} --> {end_str}\n"
            srt_content += f"{seg['text'].strip()}\n\n"
            
            counter += 1
            
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(srt_content)
