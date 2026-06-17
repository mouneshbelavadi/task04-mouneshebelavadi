import json
from pathlib import Path

def create_output_directory(base_dir: Path, timestamp: str) -> Path:
    """Creates a run-specific output directory."""
    run_dir = base_dir / f"run_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir

def save_json(data: dict | list, filepath: Path) -> None:
    """Saves data to a JSON file."""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
