"""Save transcripts of every video in a YouTube playlist to one JSONL file.

Install: uv add yt-dlp youtube-transcript-api
Run:     uv run python src/transcribe.py "PLAYLIST_URL"
"""
import json
import os
import random
import sys
import time

from youtube_transcript_api import YouTubeTranscriptApi
from yt_dlp import YoutubeDL

OUTPUT_FILE = "transcripts.jsonl"
CHUNK_SECONDS = 30
LANGUAGES = ["hi", "en-IN", "en"]  # first available one is used


def get_videos(playlist_url):
    with YoutubeDL({"extract_flat": True, "quiet": True}) as ydl:
        info = ydl.extract_info(playlist_url, download=False)
    return [(v["id"], v["title"]) for v in info["entries"] if v]


def make_chunks(snippets):
    """Group caption lines into ~30s chunks, each line in only one chunk."""
    chunk = []
    for s in snippets:
        if chunk and s.start - chunk[0].start >= CHUNK_SECONDS:
            yield int(chunk[0].start), " ".join(x.text for x in chunk)
            chunk = []
        chunk.append(s)
    if chunk:
        yield int(chunk[0].start), " ".join(x.text for x in chunk)


def main():
    if len(sys.argv) != 2:
        sys.exit('Usage: python transcribe.py "PLAYLIST_URL"')

    api = YouTubeTranscriptApi()
    videos = get_videos(sys.argv[1])
    failed = []

    done = set()  # videos saved in earlier runs
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, encoding="utf-8") as f:
            done = {json.loads(line)["video_id"] for line in f}

    with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
        for i, (video_id, title) in enumerate(videos, 1):
            if video_id in done:
                continue
            print(f"[{i}/{len(videos)}] {title}")
            time.sleep(random.uniform(10, 20))  # slow, to avoid blocks
            try:
                snippets = api.fetch(video_id, languages=LANGUAGES)
            except Exception as e:
                failed.append(title)
                print(f"   skipped: {type(e).__name__}")
                if type(e).__name__ in ("IpBlocked", "RequestBlocked"):
                    sys.exit("YouTube is blocking you. Run again later to resume.")
                continue

            for start, text in make_chunks(snippets):
                row = {
                    "video_id": video_id,
                    "title": title,
                    "start": start,
                    "url": f"https://youtu.be/{video_id}?t={start}",
                    "text": text,
                }
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()

    print(f"\nDone: {len(videos) - len(failed)} saved, {len(failed)} skipped")
    for title in failed:
        print(" -", title)


if __name__ == "__main__":
    main()