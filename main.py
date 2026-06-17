import argparse
import sys
from datetime import datetime
from pathlib import Path

# Local imports
import config
from utils.file_utils import create_output_directory, save_json
from utils.video_utils import slice_video
from phases.phase1_transcribe import transcribe_audio
from phases.phase2_identify import identify_viral_segments
from phases.phase3_assets import generate_assets
from phases.phase4_runway import process_all_brolls

def print_summary_table(packages: list[dict]) -> None:
    print("\n" + "="*80)
    print(f"{'SEGMENT':<10} | {'TIME':<15} | {'HEADLINE':<30} | {'B-ROLL PATH'}")
    print("-" * 80)
    for pkg in packages:
        idx = pkg.get('segment_index', '?')
        time_str = f"{pkg['start_time']:.1f}s-{pkg['end_time']:.1f}s"
        headline = pkg.get('viral_headline', '')[:27] + "..." if len(pkg.get('viral_headline', '')) > 30 else pkg.get('viral_headline', '')
        broll = str(pkg.get('broll_video_path', 'None'))[-20:] # just show end of path
        print(f"Seg {idx:<6} | {time_str:<15} | {headline:<30} | ...{broll}")
    print("="*80 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Multimodal Content Engine")
    parser.add_argument("--video", type=str, required=True, help="Path to the input video file (mp4, mp3, etc.)")
    parser.add_argument("--dry-run", action="store_true", help="Skip Phase 4 (Runway) and generate placeholder B-roll paths.")
    parser.add_argument("--skip-phase4", action="store_true", dest="dry_run", help="Alias for --dry-run")
    
    args = parser.parse_args()
    
    video_path = Path(args.video)
    if not video_path.exists():
        print(f"Error: Input file {video_path} does not exist.")
        sys.exit(1)
        
    dry_run = args.dry_run

    # Create run directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_out_dir = Path("output")
    run_dir = create_output_directory(base_out_dir, timestamp)
    
    print(f"Starting Multimodal Content Engine Pipeline")
    print(f"Input: {video_path}")
    print(f"Output Directory: {run_dir}")
    print(f"Dry Run (Skip Runway): {dry_run}")
    print("-" * 50)

    try:
        # Phase 1: Transcribe
        print("\n[Phase 1] Transcribing audio...")
        transcript_segments = transcribe_audio(video_path)
        print(f"✅ Phase 1 Complete: Extracted {len(transcript_segments)} transcript segments.")

        # Phase 2: Identify
        print("\n[Phase 2] Identifying viral segments...")
        viral_segments = identify_viral_segments(transcript_segments)
        print(f"✅ Phase 2 Complete: Identified {len(viral_segments)} viral segments.")

        # Phase 3: Assets
        print("\n[Phase 3] Generating assets (headlines, captions, b-roll prompts)...")
        asset_dicts = generate_assets(viral_segments, transcript_segments)
        print("✅ Phase 3 Complete: Generated assets for all segments.")

        # Phase 4: Runway B-roll Generation
        print("\n[Phase 4] Generating B-roll videos via Runway...")
        asset_dicts = process_all_brolls(asset_dicts, run_dir, dry_run=dry_run)
        print("✅ Phase 4 Complete: Handled B-roll generation.")

        # Final Assembly: Slicing video and saving metadata
        print("\n[Assembly] Slicing video clips and saving metadata...")
        for i, pkg in enumerate(asset_dicts):
            seg_dir = run_dir / f"segment_{i}"
            seg_dir.mkdir(parents=True, exist_ok=True)
            
            # Slice the video clip
            clip_path = seg_dir / f"segment_{i}_clip.mp4"
            print(f"  Slicing video for segment {i} ({pkg['start_time']:.2f}s - {pkg['end_time']:.2f}s)...")
            slice_video(video_path, pkg['start_time'], pkg['end_time'], clip_path)
            pkg["clip_path"] = str(clip_path)
            
            # Save metadata
            metadata_path = seg_dir / "metadata.json"
            save_json(pkg, metadata_path)

        # Save master JSON
        master_json_path = run_dir / "all_packages.json"
        save_json(asset_dicts, master_json_path)
        print(f"✅ Assembly Complete: Master data saved to {master_json_path}")

        # Print summary
        print_summary_table(asset_dicts)

    except Exception as e:
        print(f"\n[Error] Pipeline failed with error:\n{e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
