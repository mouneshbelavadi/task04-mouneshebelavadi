import time
import requests
from pathlib import Path
import config

def generate_broll(broll_prompt: str, output_path: Path) -> str:
    """
    Calls Runway Gen-4 API to generate a 5-second video from a text prompt.
    Polls until completion and downloads the video to output_path.
    Returns the URL of the downloaded video.
    """
    if not config.RUNWAY_API_KEY:
        raise ValueError("RUNWAY_API_KEY is not set.")

    headers = {
        "Authorization": f"Bearer {config.RUNWAY_API_KEY}",
        "X-Runway-Version": "2024-11-06"
    }

    # 1. Start task
    start_url = "https://api.dev.runwayml.com/v1/image_to_video"
    payload = {
        "promptText": broll_prompt,
        "model": "gen3a_turbo", # gen4_turbo is not public yet according to Runway API docs, but falling back to gen3a_turbo or using the requested one: 
        # Wait, the spec says "model": "gen4_turbo". Let's use exactly what's in the spec.
    }
    
    payload = {
        "promptText": broll_prompt,
        "model": "gen4_turbo",
        "duration": 5,
        "ratio": "1280:768"
    }

    try:
        response = requests.post(start_url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        task_data = response.json()
        task_id = task_data.get('id')
        
        if not task_id:
            raise RuntimeError(f"Runway API did not return a task ID. Response: {task_data}")

    except Exception as e:
        raise RuntimeError(f"Failed to start Runway task: {e}")

    # 2. Poll for completion
    poll_url = f"https://api.dev.runwayml.com/v1/tasks/{task_id}"
    start_time = time.time()
    
    while True:
        if time.time() - start_time > config.RUNWAY_TIMEOUT:
            raise TimeoutError(f"Runway task {task_id} timed out after {config.RUNWAY_TIMEOUT} seconds.")

        try:
            poll_response = requests.get(poll_url, headers=headers, timeout=10)
            poll_response.raise_for_status()
            status_data = poll_response.json()
            status = status_data.get('status')
            
            if status == "SUCCEEDED":
                output_urls = status_data.get('output', [])
                if not output_urls:
                    raise RuntimeError(f"Runway task {task_id} succeeded but returned no output URLs.")
                video_url = output_urls[0]
                break
            elif status == "FAILED":
                error_msg = status_data.get('failure', 'Unknown error')
                raise RuntimeError(f"Runway task {task_id} failed: {error_msg}")
            # Other statuses (PENDING, PROCESSING) -> keep polling
            
        except Exception as e:
            # Handle network errors during polling with a simple retry
            print(f"Warning: polling failed: {e}. Retrying...")
            pass

        time.sleep(config.RUNWAY_POLL_INTERVAL)

    # 3. Download the video
    try:
        vid_response = requests.get(video_url, stream=True, timeout=30)
        vid_response.raise_for_status()
        
        with open(output_path, 'wb') as f:
            for chunk in vid_response.iter_content(chunk_size=8192):
                f.write(chunk)
                
        return video_url

    except Exception as e:
        raise RuntimeError(f"Failed to download Runway video from {video_url}: {e}")

def process_all_brolls(asset_dicts: list[dict], output_base_dir: Path, dry_run: bool = False) -> list[dict]:
    """
    Processes the Runway b-roll generation for all segments.
    """
    for i, asset in enumerate(asset_dicts):
        seg_dir = output_base_dir / f"segment_{i}"
        seg_dir.mkdir(parents=True, exist_ok=True)
        
        broll_path = seg_dir / f"broll_{i}.mp4"
        
        if dry_run:
            # In dry-run, we just touch an empty file or write a dummy text file
            with open(broll_path, 'w') as f:
                f.write("Placeholder for b-roll video (dry-run)")
            asset["broll_video_path"] = str(broll_path)
            print(f"  Segment {i}: Generated placeholder B-roll at {broll_path}")
        else:
            prompt = asset.get('broll_prompt', '')
            if not prompt:
                print(f"  Segment {i}: Warning: empty broll_prompt")
                asset["broll_video_path"] = None
                continue
                
            try:
                print(f"  Segment {i}: Starting Runway generation...")
                generate_broll(prompt, broll_path)
                asset["broll_video_path"] = str(broll_path)
                print(f"  Segment {i}: B-roll downloaded to {broll_path}")
            except Exception as e:
                print(f"  Segment {i}: Runway generation failed: {e}")
                asset["broll_video_path"] = None
                
    return asset_dicts
