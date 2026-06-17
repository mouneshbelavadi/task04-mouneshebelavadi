import json
from groq import Groq
import config

def identify_viral_segments(transcript_segments: list[dict], num_segments: int = config.NUM_SEGMENTS, min_dur: int = config.MIN_SEGMENT_DURATION, max_dur: int = config.MAX_SEGMENT_DURATION, to_lang: str = "English") -> list[dict]:
    """
    Uses Groq to analyze a timestamped transcript and identify viral-worthy segments.
    """
    if not transcript_segments:
        raise ValueError("Transcript segments list is empty.")

    # Convert transcript to a readable format for the LLM
    transcript_text = ""
    for seg in transcript_segments:
        transcript_text += f"[{seg['start']:.2f} - {seg['end']:.2f}] {seg['text']}\n"

    if to_lang == "None":
        lang_instruction = "You MUST write the `hook_reason` in the same language as the transcript."
    else:
        lang_instruction = f"You MUST write the `hook_reason` entirely in {to_lang}."

    prompt = f"""You are a viral content strategist. Given this timestamped transcript, identify the {num_segments} most viral-worthy segments.
CRITICAL RULE: Each segment MUST have a total duration (end_time - start_time) between {min_dur} and {max_dur} seconds. 
To achieve this, you MUST combine multiple consecutive transcript lines. Do NOT just pick a single 2-second line!

{lang_instruction}

Return ONLY a JSON array of {num_segments} objects: [{{"segment_index": int, "start_time": float, "end_time": float, "hook_reason": str}}]. 
Prioritize: strong hooks, surprising facts, emotional moments, actionable tips, humor.

Transcript:
{transcript_text}"""

    client = Groq(api_key=config.GROQ_API_KEY)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output exactly the requested JSON array wrapped in a root object: {\"segments\": [...]}"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )

        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("Empty response from Groq.")

        parsed_response = json.loads(content)
        
        # Determine the key holding the array
        viral_segments = []
        if isinstance(parsed_response, list):
            viral_segments = parsed_response
        elif isinstance(parsed_response, dict):
            for val in parsed_response.values():
                if isinstance(val, list):
                    viral_segments = val
                    break
                    
        if not viral_segments or len(viral_segments) != num_segments:
            raise ValueError(f"Expected exactly {num_segments} segments, got {len(viral_segments) if viral_segments else 0}.")

        # Validation and Enforcement
        max_video_time = transcript_segments[-1]['end'] if transcript_segments else 0
        validated_segments = []
        for i, seg in enumerate(viral_segments):
            start = float(seg.get('start_time', 0))
            end = float(seg.get('end_time', 0))
            
            # Enforce constraints if LLM ignored them
            if (end - start) < min_dur:
                shortfall = min_dur - (end - start)
                start = max(0.0, start - (shortfall / 2))
                end = end + (shortfall / 2)
                
                if start == 0.0:
                    end = min_dur
                    
            if (end - start) > max_dur:
                end = start + max_dur
                
            # Clamp to actual video length
            end = min(end, max_video_time)
            if (end - start) < min_dur:
                start = max(0.0, end - min_dur)
            
            validated_segments.append({
                "segment_index": i,
                "start_time": start,
                "end_time": end,
                "hook_reason": seg.get('hook_reason', "No reason provided.")
            })

        return validated_segments

    except Exception as e:
        raise RuntimeError(f"Failed to identify viral segments: {e}")
