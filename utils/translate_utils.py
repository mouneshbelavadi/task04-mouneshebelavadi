import json
from groq import Groq
import config

def translate_transcript(transcript_segments: list[dict], to_lang: str) -> list[dict]:
    """
    Translates the text of each segment in the transcript to the target language using Groq.
    """
    client = Groq(api_key=config.GROQ_API_KEY)
    
    payload = ""
    for seg in transcript_segments:
        payload += f"ID: {seg['id']} | Text: {seg['text']}\n"
        
    prompt = f"""You are a professional native translator. Translate the following video transcript into natural, highly conversational {to_lang}.
Ensure the tone matches an engaging, viral social media video. Keep the exact same ID numbers and formatting. Return ONLY a valid JSON object with a single key "translations" containing an array of objects with "id" and "text" fields containing the translated text. Do NOT add markdown code blocks, just raw JSON.

Transcript:
{payload}
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You are a helpful translation API. Output exactly the requested JSON object wrapped in {\"translations\": [ {id, text} ]}."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        content = response.choices[0].message.content
        
        # Robust JSON cleaning
        clean_content = content.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(clean_content)
        translations = parsed.get("translations", [])
        
        translation_map = {t['id']: t['text'] for t in translations}
        for seg in transcript_segments:
            if seg['id'] in translation_map:
                seg['text'] = translation_map[seg['id']]
                
        return transcript_segments
    except Exception as e:
        print(f"Translation failed, falling back to original: {e}")
        return transcript_segments
