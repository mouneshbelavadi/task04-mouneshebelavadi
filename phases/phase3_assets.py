import json
from groq import Groq
import config

def generate_assets(viral_segments: list[dict], transcript_segments: list[dict], to_lang: str) -> list[dict]:
    """
    Uses Groq to generate summaries, headlines, captions, and B-roll prompts for each segment.
    """
    if not viral_segments:
        raise ValueError("Viral segments list is empty.")

    client = Groq(api_key=config.GROQ_API_KEY)
    asset_dicts = []

    for i, seg in enumerate(viral_segments):
        start = seg['start_time']
        end = seg['end_time']
        
        # Extract text for this segment from the full transcript
        segment_text = ""
        for t_seg in transcript_segments:
            # Simple overlap check
            if t_seg['end'] > start and t_seg['start'] < end:
                segment_text += t_seg['text'] + " "

        if to_lang == "None":
            lang_instruction = "CRITICAL: You MUST write the summary, viral_headline, instagram_caption, tiktok_caption, and broll_prompt in the original language of the transcript."
        else:
            lang_instruction = f"CRITICAL: You MUST write the summary, viral_headline, instagram_caption, tiktok_caption, and broll_prompt entirely in {to_lang}. Do NOT use English unless {to_lang} is English."

        prompt = f"""For this video segment (start: {start}s, end: {end}s, transcript: '{segment_text.strip()}'), generate a JSON object with:
- "summary": 2-3 sentence summary of the clip
- "viral_headline": punchy, curiosity-gap headline under 70 chars
- "instagram_caption": engaging caption with 5-8 relevant hashtags
- "tiktok_caption": casual, trend-aware caption with 5-8 hashtags
- "broll_prompt": detailed cinematic visual prompt (60-80 words) describing B-roll footage that would enhance this segment. Specify: scene, lighting, camera movement, subjects, mood, color palette.

{lang_instruction}"""

        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You output strict JSON objects without markdown formatting."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            content = response.choices[0].message.content
            clean_content = content.replace("```json", "").replace("```", "").strip()
            assets = json.loads(clean_content)
            
            # Combine the input segment with the generated assets
            combined_asset = {
                "segment_index": seg.get('segment_index', i),
                "start_time": start,
                "end_time": end,
                "hook_reason": seg['hook_reason'],
                "summary": assets.get('summary', ''),
                "viral_headline": assets.get('viral_headline', ''),
                "instagram_caption": assets.get('instagram_caption', ''),
                "tiktok_caption": assets.get('tiktok_caption', ''),
                "broll_prompt": assets.get('broll_prompt', '')
            }
            asset_dicts.append(combined_asset)

        except Exception as e:
            raise RuntimeError(f"Failed to generate assets for segment {i}: {e}")

    return asset_dicts
