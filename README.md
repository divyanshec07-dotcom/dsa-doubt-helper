# DSA Doubt Helper

**Ask a DSA doubt in Hinglish. Get a short answer and the exact moment in the lecture that explains it.**

Students shouldn't have to scrub through a 60+ hour playlist to clear a one-minute doubt. This is a Retrieval-Augmented Generation (RAG) app that finds that minute for them.

**[Live demo](https://dsa-doubt-helper.onrender.com)** (free hosting, so the first visit can take about a minute)

## Features

- **Hinglish in, Hinglish out**, even though the transcripts are in English.
- **Timestamped source:** the video plays on the same page, from the relevant section.
- **Grounded answers:** the model is told to use only lecture excerpts and to say when it can't find one.
- **REST API** with input validation and interactive docs at `/docs`.

## Architecture

```mermaid
flowchart LR
    T[Lecture transcripts] --> C[30s chunks] --> E[BGE embeddings] --> Q[(Qdrant)]
    U[Hinglish doubt] --> R[Rewrite in English] --> S[Vector search, top 10]
    Q --> S --> L[LLM on Groq] --> A[Answer and video timestamp]
```

## Engineering decisions

| Problem | Solution |
|---|---|
| Hinglish questions matched English transcripts poorly | Rewrite the doubt as an English query before searching |
| Links pointed to the wrong section because a line was in two chunks | Removed the overlap and shortened chunks to about 30s |
| YouTube blocked bulk caption requests | Switched to the playlist creator's published transcripts |
| A top search hit isn't always the one with the answer | The LLM reports which excerpt it used, and only that one is linked |

**Stack:** Python, FastAPI, Qdrant, FastEmbed, Groq, HTML/CSS/JS

## Next steps

- An evaluation set of real doubts to measure retrieval accuracy
- Per-user rate limiting (today it is one limit for the whole site)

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
