#!/usr/bin/env python3
"""Transcribe an audio file with a locally available whisper backend.

Designed for the Codex environment, where no built-in ASR tool exists.
Auto-detects backends in priority order:

    1. faster-whisper  (Python package, recommended)
    2. whisper.cpp     (whisper-cli / main binary)
    3. openai-whisper  (whisper CLI from OpenAI)

Emits a Markdown transcript with [HH:MM:SS] timestamps, suitable as
transcript_raw.md for downstream meeting-minutes processing.

Usage:
    python transcribe.py --check
    python transcribe.py <audio> [--model medium] [--language zh] \
        [--output transcript_raw.md] [--backend auto]
"""

import argparse
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path


def fmt_ts(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def detect_backends() -> dict:
    """Return available backend names -> executable/module info."""
    backends = {}
    if importlib.util.find_spec("faster_whisper") is not None:
        backends["faster-whisper"] = "python:faster_whisper"
    for exe in ("whisper-cli", "main", "whisper"):
        path = shutil.which(exe)
        if path:
            key = "whisper.cpp" if exe in ("whisper-cli", "main") else "openai-whisper"
            if key not in backends:
                backends[key] = f"exe:{path}"
    return backends


def run_faster_whisper(audio: Path, model: str, language: str | None, info: str) -> list[tuple[float, str]]:
    from faster_whisper import WhisperModel
    kwargs = {"device": "auto", "compute_type": "int8"}
    m = WhisperModel(model, **kwargs)
    segments, _meta = m.transcribe(
        str(audio),
        language=language,
        vad_filter=True,
        beam_size=5,
    )
    return [(seg.start, seg.text.strip()) for seg in segments if seg.text.strip()]


def run_whisper_cpp(audio: Path, model: str, language: str | None, info: str) -> list[tuple[float, str]]:
    exe = info.split("exe:", 1)[1]
    cmd = [exe, "-f", str(audio), "-m", model, "-ot", "json"]
    if language:
        cmd += ["-l", language]
    subprocess.run(cmd, check=True)
    # whisper.cpp with -ot json writes <audio>.json next to the file
    json_path = audio.with_suffix(".json")
    import json
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return [(float(t["t0"]) / 1000.0, t["text"].strip()) for t in data.get("transcription", []) if t.get("text", "").strip()]


def run_openai_whisper(audio: Path, model: str, language: str | None, info: str) -> list[tuple[float, str]]:
    exe = info.split("exe:", 1)[1]
    work = audio.parent
    cmd = [exe, str(audio), "--model", model, "--output_format", "json", "--output_dir", str(work)]
    if language:
        cmd += ["--language", language]
    subprocess.run(cmd, check=True)
    json_path = work / (audio.stem + ".json")
    import json
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return [(float(seg["start"]), seg["text"].strip()) for seg in data.get("segments", []) if seg.get("text", "").strip()]


RUNNERS = {
    "faster-whisper": run_faster_whisper,
    "whisper.cpp": run_whisper_cpp,
    "openai-whisper": run_openai_whisper,
}


def install_hint() -> str:
    return (
        "No whisper backend found. Install one of:\n"
        "  pip install faster-whisper            # recommended; good Chinese support\n"
        "  pip install openai-whisper            # OpenAI CLI (needs ffmpeg)\n"
        "  whisper.cpp: https://github.com/ggml-org/whisper.cpp\n"
        "Then re-run: python transcribe.py --check"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Transcribe audio with a local whisper backend.")
    parser.add_argument("audio", nargs="?", type=Path, help="Path to the audio file")
    parser.add_argument("--check", action="store_true", help="Check available backends and exit")
    parser.add_argument("--model", default="medium", help="Model size/name (default: medium)")
    parser.add_argument("--language", default=None, help="Language code e.g. zh, en (default: auto-detect)")
    parser.add_argument("--output", type=Path, default=Path("transcript_raw.md"), help="Output markdown path")
    parser.add_argument("--backend", default="auto", choices=["auto", "faster-whisper", "whisper.cpp", "openai-whisper"],
                        help="Force a backend (default: auto)")
    args = parser.parse_args()

    backends = detect_backends()
    print("Detected backends:", ", ".join(backends) if backends else "(none)")

    if args.check:
        if not backends:
            print(install_hint())
            return 1
        print("Ready. Available:", ", ".join(backends))
        return 0

    if args.audio is None:
        parser.error("audio path is required unless --check is used")
    if not args.audio.is_file():
        print(f"Error: audio file not found: {args.audio}", file=sys.stderr)
        return 2
    if not backends:
        print(install_hint(), file=sys.stderr)
        return 3

    if args.backend != "auto" and args.backend not in backends:
        print(f"Error: requested backend '{args.backend}' is not available.", file=sys.stderr)
        return 3

    backend = args.backend if args.backend != "auto" else next(iter(RUNNERS))
    # pick first available in priority order when auto
    if args.backend == "auto":
        backend = next(k for k in RUNNERS if k in backends)

    print(f"Transcribing with {backend} (model={args.model}, language={args.language or 'auto'}) ...")
    try:
        segments = RUNNERS[backend](args.audio, args.model, args.language, backends[backend])
    except Exception as e:
        print(f"Transcription failed with {backend}: {e}", file=sys.stderr)
        return 4

    lines = ["# 原始转写底稿", ""]
    for start, text in segments:
        lines.append(f"[{fmt_ts(start)}] {text}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Done. {len(segments)} segments -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
