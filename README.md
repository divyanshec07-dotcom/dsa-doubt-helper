# DSA Doubt Helper

Ask a DSA doubt in Hinglish and get a short answer, plus the lecture video starting where it is explained.

## How it works

1. Lecture transcripts are split into ~30 second chunks.
2. Chunks are embedded with `intfloat/multilingual-e5-small` and stored in Qdrant.
3. Your question is turned into an English search query.
4. The closest chunks go to an LLM on Groq, which answers only from them.

**Stack:** Python, FastAPI, Qdrant, sentence-transformers, Groq, plain HTML/CSS/JS.

## Setup

You need [uv](https://docs.astral.sh/uv/), a Qdrant cluster and a Groq API key.

```bash
uv sync
```

Create a `.env` file:

```
QDRANT_URL=your_cluster_url
QDRANT_API_KEY=your_qdrant_key
GROQ_API_KEY=your_groq_key
```

Put the transcript JSON files in `creator_transcripts/` (not included in this repo), then:

```bash
uv run import_creator.py
uv run ingest.py
uv run uvicorn api:app --reload
```

Open http://127.0.0.1:8000

## Credits

Lectures and transcripts are from the DSA Patterns playlist by [Padho with Pratyush](https://youtube.com/playlist?list=PLbJhGqY-mq47k_WLUtzVjmarUm1EuXPj2). This is a learning project built on that material.