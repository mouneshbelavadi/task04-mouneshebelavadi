import os
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
import json
import uuid
import threading
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import yt_dlp

import config
from phases.phase1_transcribe import transcribe_audio
from phases.phase2_identify import identify_viral_segments
from phases.phase3_assets import generate_assets
from utils.video_utils import slice_and_burn_subtitles
from utils.srt_utils import generate_srt

app = FastAPI(title="Multimodal Content Engine API")

# Serve static files for dashboard and outputs
app.mount("/dashboard", StaticFiles(directory="dashboard", html=True), name="dashboard")
app.mount("/output", StaticFiles(directory="output"), name="output")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

job_status = {}

def run_pipeline_task(job_id: str, video_path: str, num_segments: int, min_dur: int, max_dur: int, from_lang: str, to_lang: str):
    try:
        job_status[job_id]["step"] = f"Transcribing & Translating to {to_lang}..."
        video_p = Path(video_path)
        transcript = transcribe_audio(video_p, from_lang, to_lang)
        job_status[job_id]["progress"] = 25
        
        job_status[job_id]["step"] = f"Identifying {num_segments} viral segments..."
        viral_segments = identify_viral_segments(transcript, num_segments, min_dur, max_dur, to_lang)
        job_status[job_id]["progress"] = 50
        
        job_status[job_id]["step"] = "Generating hooks & captions..."
        packages = generate_assets(viral_segments, transcript, to_lang)
        job_status[job_id]["progress"] = 75
        
        job_status[job_id]["step"] = "Slicing final clips..."
        run_name = f"run_{job_id}"
        run_dir = Path("output") / run_name
        run_dir.mkdir(parents=True, exist_ok=True)
        
        for pkg in packages:
            seg_dir = run_dir / f"segment_{pkg['segment_index']}"
            seg_dir.mkdir(exist_ok=True)
            
            srt_path = seg_dir / f"subtitles_{pkg['segment_index']}.srt"
            clip_path = seg_dir / f"segment_{pkg['segment_index']}_clip.mp4"
            
            # Generate SRT and burn subtitles
            generate_srt(transcript, pkg['start_time'], pkg['end_time'], srt_path)
            slice_and_burn_subtitles(video_p, pkg['start_time'], pkg['end_time'], srt_path, clip_path)
            
            pkg['clip_path'] = str(clip_path)
            pkg['broll_video_path'] = "None"
        
        job_status[job_id]["step"] = "Finishing up..."
        with open(run_dir / "all_packages.json", "w", encoding="utf-8") as f:
            json.dump(packages, f, indent=4, ensure_ascii=False)
            
        job_status[job_id]["progress"] = 100
        job_status[job_id]["step"] = "Complete"
        job_status[job_id]["status"] = "success"
        job_status[job_id]["results"] = packages
        job_status[job_id]["run_name"] = run_name
        
    except Exception as e:
        print(f"Error in job {job_id}: {e}")
        job_status[job_id]["status"] = "failed"
        job_status[job_id]["error"] = str(e)


@app.post("/api/upload")
async def upload_video(
    video: UploadFile = File(...),
    from_lang: str = Form("Auto Detect"),
    to_lang: str = Form("English"),
    num_segments: int = Form(5),
    min_dur: int = Form(15),
    max_dur: int = Form(60)
):
    job_id = str(uuid.uuid4())[:8]
    job_status[job_id] = {
        "status": "running", 
        "progress": 5, 
        "step": "Uploading file...", 
        "results": None
    }
    
    upload_dir = Path("uploads")
    upload_dir.mkdir(exist_ok=True)
    file_path = upload_dir / f"{job_id}_{video.filename}"
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(video.file, buffer)
        
    # Run the processing pipeline in a background thread
    threading.Thread(target=run_pipeline_task, args=(job_id, str(file_path), num_segments, min_dur, max_dur, from_lang, to_lang)).start()
    
    return {"job_id": job_id}

@app.post("/api/youtube")
async def youtube_upload(
    url: str = Form(...),
    from_lang: str = Form("Auto Detect"),
    to_lang: str = Form("English"),
    num_segments: int = Form(5),
    min_dur: int = Form(15),
    max_dur: int = Form(60)
):
    job_id = str(uuid.uuid4())[:8]
    job_status[job_id] = {
        "status": "running", 
        "progress": 5, 
        "step": "Downloading from YouTube...", 
        "results": None
    }
    
    upload_dir = Path("uploads")
    upload_dir.mkdir(exist_ok=True)
    file_path = upload_dir / f"{job_id}_youtube.mp4"
    
    def bg_task():
        try:
            ydl_opts = {
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                'outtmpl': str(file_path),
                'merge_output_format': 'mp4',
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
                
            run_pipeline_task(job_id, str(file_path), num_segments, min_dur, max_dur, from_lang, to_lang)
        except Exception as e:
            print(f"YouTube Download Error: {e}")
            job_status[job_id]["status"] = "failed"
            job_status[job_id]["error"] = f"YouTube Download failed: {e}"
            
    threading.Thread(target=bg_task).start()
    return {"job_id": job_id}

@app.get("/api/status/{job_id}")
async def get_status(job_id: str):
    if job_id not in job_status:
        return JSONResponse(status_code=404, content={"error": "Job not found"})
    return job_status[job_id]

@app.get("/")
def read_root():
    return RedirectResponse(url="/dashboard/index.html")
