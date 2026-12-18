#!/usr/bin/env python3
"""
Find the most recent Tripo / browser-downloaded 3D model and stage it in the
workspace. Standard library only.

Examples:
  python collect_latest_model.py --within-minutes 30 --destination tripo3d/job-001
  python collect_latest_model.py --path "<Downloads>/model.glb" --destination ...
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import zipfile
from pathlib import Path

MODEL_EXTS = [".glb", ".gltf", ".fbx", ".obj", ".stl", ".usdz"]
ALL_EXTS = set(MODEL_EXTS + [".zip"])


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--within-minutes", type=int, default=30)
    parser.add_argument("--destination", default="")
    parser.add_argument("--path", default="")
    parser.add_argument("--extract-zip", action="store_true")
    return parser.parse_args()


def candidate_dirs():
    home = Path.home()
    dirs = [home / "Downloads", home / "涓嬭浇", home / "Desktop", home / "妗岄潰"]
    dsh_home = Path(os.environ.get("DSH_HOME", home / ".dsh"))
    dirs.append(dsh_home / "dsh-builtin-browser-host")
    seen = []
    for directory in dirs:
        try:
            if directory.is_dir() and directory not in seen:
                seen.append(directory)
        except OSError:
            pass
    return seen


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = parse_args()
    destination = Path(args.destination or Path.cwd() / "tripo3d" / "downloads").resolve()

    candidates = []
    if args.path:
        explicit = Path(args.path).expanduser().resolve()
        if not explicit.is_file():
            print(json.dumps({"ok": False, "error": f"File not found: {explicit}"}, ensure_ascii=False))
            return 1
        candidates.append(explicit)
    else:
        cutoff = time.time() - abs(args.within_minutes) * 60
        for directory in candidate_dirs():
            try:
                for entry in directory.iterdir():
                    try:
                        if entry.is_file() and entry.suffix.lower() in ALL_EXTS and entry.stat().st_mtime >= cutoff:
                            candidates.append(entry.resolve())
                    except OSError:
                        continue
            except OSError:
                continue

    if not candidates:
        print(json.dumps({"ok": False, "error": f"No recent model or zip found within {args.within_minutes} minutes. Looked in: {[str(d) for d in candidate_dirs()]}"}, ensure_ascii=False))
        return 1

    candidates = sorted(set(candidates), key=lambda p: p.stat().st_mtime, reverse=True)
    chosen = candidates[0]
    destination.mkdir(parents=True, exist_ok=True)
    copied = destination / chosen.name
    if copied.resolve() != chosen.resolve():
        shutil.copy2(chosen, copied)

    models = []
    zip_info = None
    if chosen.suffix.lower() == ".zip":
        extract_dir = destination / (chosen.stem + "-extracted")
        extract_dir.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(copied) as archive:
                archive.extractall(extract_dir)
            files = [p for p in extract_dir.rglob("*") if p.is_file()]
            models = [str(p) for p in files if p.suffix.lower() in MODEL_EXTS]
            zip_info = {"extractedTo": str(extract_dir), "fileCount": len(files), "models": models}
        except Exception as exc:
            print(json.dumps({"ok": False, "error": f"Zip extraction failed: {exc}", "copied": str(copied)}, ensure_ascii=False))
            return 1
    else:
        models = [str(copied)]

    preferred = None
    for ext in [".glb", ".gltf", ".fbx", ".obj", ".stl", ".usdz"]:
        for model in models:
            if Path(model).suffix.lower() == ext:
                preferred = model
                break
        if preferred:
            break

    result = {
        "ok": True,
        "source": str(chosen),
        "copied": str(copied),
        "chosenExtension": chosen.suffix.lower(),
        "modified": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(chosen.stat().st_mtime)),
        "candidates": [
            {
                "path": str(p),
                "modified": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(p.stat().st_mtime)),
                "size": p.stat().st_size,
            }
            for p in candidates[:8]
        ],
        "models": models,
        "preferredModel": preferred,
        "zip": zip_info,
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        raise SystemExit(1)
