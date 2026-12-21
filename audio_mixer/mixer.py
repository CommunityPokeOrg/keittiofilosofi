"""Duck background music under speech with ffmpeg sidechain compression and normalize the result.

Usage:
    python -m audio_mixer.mixer --speech speech.wav --music music.mp3 --out episode.wav

Requires ffmpeg and ffprobe on PATH.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def check_ffmpeg() -> None:
    """Raise RuntimeError if ffmpeg is not installed."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH. Install ffmpeg first.")


def build_filter_graph(
    threshold: float = 0.03,
    ratio: float = 8.0,
    attack_ms: float = 20.0,
    release_ms: float = 400.0,
    music_gain_db: float = -3.0,
    target_lufs: float = -16.0,
    true_peak_db: float = -1.5,
    lra: float = 11.0,
) -> str:
    """Return the ffmpeg filter_complex string.

    Input 0 is speech, input 1 is background music.
    The speech track is split: one copy is mixed with the music, the other copy
    keys the sidechain compressor so music ducks whenever speech is present.
    The mixed output is then loudness-normalized with loudnorm (EBU R128).
    """
    return (
        f"[1:a]volume={music_gain_db}dB[music];"
        "[0:a]asplit=2[speech_main][speech_key];"
        f"[music][speech_key]sidechaincompress=threshold={threshold}:ratio={ratio}"
        f":attack={attack_ms}:release={release_ms}[ducked];"
        "[speech_main][ducked]amix=inputs=2:duration=first:dropout_transition=0[mixed];"
        f"[mixed]loudnorm=I={target_lufs}:TP={true_peak_db}:LRA={lra}[out]"
    )


def mix(
    speech: Path,
    music: Path,
    out: Path,
    sample_rate: int = 44100,
    **filter_kwargs: float,
) -> None:
    """Mix speech over ducked background music and write the result to out."""
    check_ffmpeg()
    if not speech.exists():
        raise FileNotFoundError(speech)
    if not music.exists():
        raise FileNotFoundError(music)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(speech),
        "-stream_loop",
        "-1",
        "-i",
        str(music),
        "-filter_complex",
        build_filter_graph(**filter_kwargs),
        "-map",
        "[out]",
        "-ar",
        str(sample_rate),
        "-ac",
        "2",
        str(out),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{result.stderr}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Duck music under speech and normalize loudness.")
    parser.add_argument("--speech", type=Path, required=True, help="Speech/voice track (sidechain key).")
    parser.add_argument("--music", type=Path, required=True, help="Background music track.")
    parser.add_argument("--out", type=Path, required=True, help="Output file, e.g. episode.wav.")
    parser.add_argument("--threshold", type=float, default=0.03)
    parser.add_argument("--ratio", type=float, default=8.0)
    parser.add_argument("--music-gain-db", type=float, default=-3.0)
    parser.add_argument("--target-lufs", type=float, default=-16.0)
    args = parser.parse_args(argv)
    try:
        mix(
            args.speech,
            args.music,
            args.out,
            threshold=args.threshold,
            ratio=args.ratio,
            music_gain_db=args.music_gain_db,
            target_lufs=args.target_lufs,
        )
    except (RuntimeError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
