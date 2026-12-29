"""Convert the creator's transcript JSON files into transcripts.jsonl.

Copy his JSON files into creator_transcripts/, then run:
    uv run import_creator.py
Transcripts by the playlist creator's project; credit it in your README.
"""
import json
import os
from pathlib import Path
from types import SimpleNamespace

from transcribe import OUTPUT_FILE, make_chunks

rows, imported = [], set()

for path in Path("creator_transcripts").glob("*.json"):
    data = json.loads(path.read_text(encoding="utf-8"))
    video_id = data["video_id"]
    imported.add(video_id)
    segments = [SimpleNamespace(**s) for s in data["segments"]]
    for start, text in make_chunks(segments):
        rows.append({
            "video_id": video_id,
            "title": data["title"],
            "start": start,
            # start the video 5 seconds early so nothing is missed
            "url": f"https://youtu.be/{video_id}?t={max(start - 5, 0)}",
            "text": text.strip(),
        })

if not imported:
    raise SystemExit("No .json files found in creator_transcripts/")

# keep your own rows only for videos he doesn't have
if os.path.exists(OUTPUT_FILE):
    with open(OUTPUT_FILE, encoding="utf-8") as f:
        old = [json.loads(line) for line in f]
    rows += [r for r in old if r["video_id"] not in imported]

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Imported {len(imported)} videos, {len(rows)} chunks in total")