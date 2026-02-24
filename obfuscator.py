
import argparse
import sys
from pathlib import Path

import ffmpeg

# --- Tunable parameters ---
WIDTH = 1080
HEIGHT = 1920
ZOOM_FACTOR = 1.05   # 105% scale before cropping back
SPEED_FACTOR = 1.05  # 5% speed-up on both audio and video

INPUT_DIR = Path("formatted")
OUTPUT_DIR = Path("obfuscated")


def obfuscate_video(input_path: Path, output_path: Path) -> None:
    """Apply slight zoom and tempo shift to alter video hash."""
    stream = ffmpeg.input(str(input_path))
    video = (
        stream.video
        .filter("scale", int(WIDTH * ZOOM_FACTOR), int(HEIGHT * ZOOM_FACTOR))
        .filter("crop", WIDTH, HEIGHT)
        .filter("setpts", f"PTS/{SPEED_FACTOR}")
    )
    audio = stream.audio.filter("atempo", SPEED_FACTOR)
    (
        ffmpeg
        .output(video, audio, str(output_path),
                map_metadata=-1,
                movflags="+faststart",
                vcodec="libx264",
                acodec="aac",
                **{"b:a": "128k"})
        .overwrite_output()
        .run(quiet=True)
    )


def main():
    parser = argparse.ArgumentParser(description="Obfuscate formatted mp4s for IG Reels.")
    parser.add_argument("--input-dir", type=Path, default=INPUT_DIR, help="Directory with formatted mp4s")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="Directory for obfuscated output")
    args = parser.parse_args()

    src = args.input_dir
    dst = args.output_dir

    if not src.exists():
        print(f"Input directory '{src}' does not exist. Run scraper.py first.")
        sys.exit(1)

    files = list(src.glob("*.mp4"))
    if not files:
        print(f"No mp4 files found in '{src}'.")
        sys.exit(1)

    dst.mkdir(exist_ok=True)
    print(f"Obfuscating {len(files)} file(s)")

    for f in files:
        out = dst / f.name
        try:
            obfuscate_video(f, out)
            print(f"  → {out}")
        except ffmpeg.Error as e:
            print(f"  [skip] ffmpeg error on {f.name}: {e.stderr}")


if __name__ == "__main__":
    main()
