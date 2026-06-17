# Multimodal Content Engine

A complete Python-based pipeline that accepts a 10-minute MP4/MP3 video file, automatically processes it through 4 AI phases, and outputs 5 complete content packages. Each package includes a timestamped cut, a viral headline, a social media caption, and an AI-generated B-roll video clip.

## Features

- **Phase 1: Transcribe**: Uses OpenAI's Whisper model to transcribe the audio and return timestamped segments.
- **Phase 2: Identify**: Uses GPT-4o to analyze the transcript and identify the 5 most viral-worthy segments.
- **Phase 3: Assets**: Uses GPT-4o to generate summaries, headlines, Instagram/TikTok captions, and B-roll video prompts for each segment.
- **Phase 4: Runway**: Uses Runway Gen-4 API to generate B-roll videos from the prompts.

## Setup Instructions

1. **Clone the repository** (if applicable).
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure API Keys**:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Add your [OpenAI API Key](https://platform.openai.com/api-keys).
   - Add your [Runway API Key](https://docs.runwayml.com/).

## Usage

Run the pipeline using the orchestrator:

```bash
python main.py --video path/to/your/video.mp4
```

### Options
- `--dry-run` or `--skip-phase4`: Skips Phase 4 (Runway) and generates placeholder B-roll paths for testing without spending Runway credits.

## Output Folder Structure

Outputs are generated in an `output/run_{timestamp}/` directory. Inside, you will find:
- Individual folders for each segment (`segment_0`, `segment_1`, ...).
- Each segment folder contains:
  - `segment_{i}_clip.mp4`: The sliced video.
  - `broll_{i}.mp4`: The generated B-roll (or placeholder if `--dry-run`).
  - `metadata.json`: The generated assets (headline, captions, etc.).
- `all_packages.json`: A master file containing the combined metadata for all 5 packages.
