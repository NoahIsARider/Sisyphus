"""Optional chapter checkpoints for the terminal edition."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


def load_checkpoint(path, state_type, scene_count):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or type(payload.get("version")) is not int or payload["version"] != 1:
        raise ValueError("Unsupported checkpoint version.")
    values = payload.get("state")
    defaults = asdict(state_type())
    if not isinstance(values, dict) or values.keys() != defaults.keys():
        raise ValueError("Checkpoint has an invalid state.")
    for name, default in defaults.items():
        value = values[name]
        if type(value) is not type(default):
            raise ValueError(f"Invalid checkpoint field: {name}.")
        if isinstance(value, list) and any(not isinstance(item, str) for item in value):
            raise ValueError(f"Invalid checkpoint notes: {name}.")
    if not 1 <= values["chapter"] <= scene_count:
        raise ValueError("Checkpoint chapter is out of range.")
    if any(not 0 <= values[name] <= 8 for name in ("courage", "lucidity", "reason")):
        raise ValueError("Checkpoint scores are out of range.")
    if values["low_lucidity_streak"] < 0 or values["omen_marks"] != len(values["omens"]):
        raise ValueError("Checkpoint counters are invalid.")
    return state_type(**values)


def save_checkpoint(path, state):
    payload = {"version": 1, "state": asdict(state)}
    temporary_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temporary_path = Path(file.name)
            json.dump(payload, file, ensure_ascii=False)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def run_terminal(state_type, scene_count, play):
    parser = argparse.ArgumentParser(description="Sisyphus")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--checkpoint", type=Path, help="save after each scene to a new file")
    mode.add_argument("--resume", type=Path, help="continue from a saved scene boundary")
    args = parser.parse_args()
    try:
        if args.resume is not None:
            state = load_checkpoint(args.resume, state_type, scene_count)
            play(state, lambda progress: save_checkpoint(args.resume, progress))
        elif args.checkpoint is not None:
            if args.checkpoint.exists():
                parser.error("Checkpoint already exists. Use --resume or choose a new file.")
            play(checkpoint=lambda progress: save_checkpoint(args.checkpoint, progress))
        else:
            play()
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Checkpoint error: {exc}\n")
