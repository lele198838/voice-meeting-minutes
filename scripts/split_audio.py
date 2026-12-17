#!/usr/bin/env python3
"""Split a long audio file into fixed-duration chunks for staged transcription.

Requires ffmpeg/ffprobe on PATH. Produces <out-dir>/manifest.json describing the
chunks (index, start time, path) so transcripts can be re-assembled in order.

Usage:
    python split_audio.py <audio> [--segment 3600] [--out-dir ./chunks] [--format mp3]
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def probe_duration(path: Path) -> float:
    result = run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ])
    return float(result.stdout.strip())


def human_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Split long audio into chunks.")
    parser.add_argument("audio", type=Path, help="Path to the source audio file")
    parser.add_argument("--segment", type=int, default=3600,
                        help="Chunk length in seconds (default: 3600)")
    parser.add_argument("--out-dir", type=Path, default=Path("./chunks"),
                        help="Directory to write chunks and manifest.json")
    parser.add_argument("--format", default="mp3",
                        help="Output chunk container/codec (default: mp3)")
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("Error: ffmpeg and ffprobe must be installed and on PATH.", file=sys.stderr)
        return 2
    if not args.audio.is_file():
        print(f"Error: audio file not found: {args.audio}", file=sys.stderr)
        return 2
    if args.segment <= 0:
        print("Error: --segment must be a positive integer.", file=sys.stderr)
        return 2

    duration = probe_duration(args.audio)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "source": str(args.audio.resolve()),
        "duration_seconds": round(duration, 2),
        "segment_seconds": args.segment,
        "total_chunks": max(1, int((duration + args.segment - 1) // args.segment)),
        "chunks": [],
    }

    if duration <= args.segment:
        # No split needed: reference the original file directly.
        manifest["chunks"].append({
            "index": 0,
            "start": 0.0,
            "end": round(duration, 2),
            "path": str(args.audio.resolve()),
            "split": False,
        })
    else:
        ext = args.format.lstrip(".")
        for i, start in enumerate(range(0, int(duration), args.segment)):
            out_file = args.out_dir / f"part_{i:03d}.{ext}"
            run([
                "ffmpeg", "-y", "-v", "error",
                "-ss", str(start), "-i", str(args.audio),
                "-t", str(args.segment),
                "-vn", str(out_file),
            ])
            manifest["chunks"].append({
                "index": i,
                "start": float(start),
                "end": round(min(start + args.segment, duration), 2),
                "path": str(out_file.resolve()),
                "split": True,
            })
            print(f"[{i}] {human_time(start)} -> {out_file}")

    manifest_path = args.out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDone. Total {manifest['total_chunks']} chunk(s). "
          f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
