
import argparse
import sys
from pathlib import Path

import ffmpeg
import praw
import yt_dlp

from config import get_settings

# --- Tunable parameters ---
WIDTH = 1080
HEIGHT = 1920
MAX_DURATION = 60  # seconds

DOWNLOAD_DIR = Path("downloads")
OUTPUT_DIR = Path("formatted")


def fetch_video_posts(reddit: praw.Reddit) -> list[dict]:
    """Return list of {url, title} for video posts across target subreddits."""
    cfg = get_settings()
    posts = []
    for sub_name in cfg.target_subreddits:
        subreddit = reddit.subreddit(sub_name)
        for post in subreddit.hot(limit=cfg.fetch_limit):
            if getattr(post, "is_video", False):
                posts.append({"url": f"https://www.reddit.com{post.permalink}", "title": post.title, "id": post.id})
    return posts


def download_video(url: str, post_id: str) -> Path | None:
    """Download best muxed mp4 via yt-dlp. Returns output path or None on failure."""
    DOWNLOAD_DIR.mkdir(exist_ok=True)
    out_template = str(DOWNLOAD_DIR / f"{post_id}.%(ext)s")
    opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": out_template,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
    except Exception as e:
        print(f"[skip] download failed for {post_id}: {e}")
        return None

    result = DOWNLOAD_DIR / f"{post_id}.mp4"
    return result if result.exists() else None


def format_video(input_path: Path, output_path: Path) -> None:
    """Crop/pad to 9:16 (1080x1920), trim to MAX_DURATION, strip metadata."""
    stream = ffmpeg.input(str(input_path), t=MAX_DURATION)
    video = (
        stream.video
        .filter("scale", WIDTH, -2)
        .filter("pad", WIDTH, HEIGHT, "(ow-iw)/2", "(oh-ih)/2")
        .filter("crop", WIDTH, HEIGHT)
    )
    audio = stream.audio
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
    parser = argparse.ArgumentParser(description="Scrape Reddit videos and format for IG Reels.")
    parser.parse_args()

    cfg = get_settings()
    reddit = praw.Reddit(
        client_id=cfg.reddit_client_id,
        client_secret=cfg.reddit_client_secret,
        user_agent=cfg.reddit_user_agent,
    )

    posts = fetch_video_posts(reddit)
    print(f"Found {len(posts)} video post(s)")

    OUTPUT_DIR.mkdir(exist_ok=True)

    for post in posts:
        print(f"Processing: {post['title'][:60]}")
        raw = download_video(post["url"], post["id"])
        if raw is None:
            continue

        formatted = OUTPUT_DIR / f"{post['id']}.mp4"
        try:
            format_video(raw, formatted)
            print(f"  → {formatted}")
        except ffmpeg.Error as e:
            print(f"  [skip] ffmpeg error: {e.stderr}")


if __name__ == "__main__":
    main()
