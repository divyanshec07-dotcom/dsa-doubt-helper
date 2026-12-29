"""Turn copied YouTube transcripts into transcripts.jsonl.

Save each one as manual/<number>.txt, where <number> is the video's
position in the playlist (Episode 2 is manual/2.txt).
Run: uv run import_manual.py "PLAYLIST_URL"
"""
import json
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

from transcribe import OUTPUT_FILE, get_videos, make_chunks

# Matches "1:031 minute, 3 seconds": the time, then YouTube's spoken label
STAMP = re.compile(
    r"^((?:\d+:)?\d{1,2}:\d{2})"
    r"(?:\d+ hours?(?:, )?)?(?:\d+ minutes?(?:, )?)?(?:\d+ seconds?)?",
    re.M,
)


def parse(raw):
    raw = raw.split("\nNext:")[0]  # drop the "Next: ..." footer
    parts = STAMP.split(raw)[1:]  # [time, text, time, text, ...]
    for stamp, text in zip(parts[::2], parts[1::2]):
        seconds = 0
        for n in stamp.split(":"):
            seconds = seconds * 60 + int(n)
        yield SimpleNamespace(start=seconds, text=" ".join(text.split()))


def main():
    if len(sys.argv) != 2:
        sys.exit('Usage: uv run import_manual.py "PLAYLIST_URL"')
    videos = get_videos(sys.argv[1])

    rows = []
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f]

    for path in Path("manual").glob("*.txt"):
        video_id, title = videos[int(path.stem) - 1]
        rows = [r for r in rows if r["video_id"] != video_id]  # no duplicates
        snippets = list(parse(path.read_text(encoding="utf-8-sig")))
        for start, text in make_chunks(snippets):
            rows.append({
                "video_id": video_id,
                "title": title,
                "start": start,
                "url": f"https://youtu.be/{video_id}?t={start}",
                "text": text,
            })
        print(f"{path.name}: {len(snippets)} lines -> {title}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
