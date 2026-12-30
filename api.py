"""FastAPI backend for the DSA doubt helper.

Run: uv run uvicorn api:app --reload
Docs: http://127.0.0.1:8000/docs
"""
import os
import re
import time
from collections import deque

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from groq import Groq
from pydantic import BaseModel, Field
from qdrant_client import QdrantClient
from fastembed import TextEmbedding

load_dotenv()
qdrant = QdrantClient(
    url=os.getenv("QDRANT_URL"), api_key=os.getenv("QDRANT_API_KEY")
)
groq = Groq(api_key=os.getenv("GROQ_API_KEY"))
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
embedder = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir="models")
recent = deque()  # times of recent questions

SYSTEM_PROMPT = """You are a DSA revision helper for students.
Answer in simple Hinglish written in Roman (English) letters, never Devanagari.
Use only the video excerpts given. They are auto-generated transcripts, so they
may have small mistakes. If the answer is not in them, say
"Ye abhi videos mein nahi mila" and do not guess.
Keep it short, in plain text without Markdown. Do not write any links.
On the last line write SOURCE: <number of the excerpt that has the answer>,
or SOURCE: 0 if none has it."""

app = FastAPI(title="DSA Doubt Helper")


class Doubt(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Source(BaseModel):
    title: str
    url: str


class Answer(BaseModel):
    answer: str
    source: Source | None = None


def to_english(question):
    """Transcripts are in English, so search with an English question."""
    reply = groq.chat.completions.create(
        model=GROQ_MODEL,
        temperature=0,
        messages=[{
            "role": "user",
            "content": "Rewrite this DSA doubt as a short English search query."
            " Reply with the query only.\n\n" + question,
        }],
    )
    return reply.choices[0].message.content.strip()


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=Answer)
def ask(doubt: Doubt):
    # Limit for the whole site, to protect the Groq quota
    now = time.time()
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= 10:
        raise HTTPException(429, "Too many questions, try again in a minute")
    recent.append(now)

    try:
        search_text = to_english(doubt.question)
        print("searching for:", search_text)
        vector = next(iter(embedder.query_embed(search_text)))
        points = qdrant.query_points(
            collection_name="dsa_videos_bge", query=vector.tolist(), limit=10
        ).points
        context = "\n\n".join(
            f"Excerpt {n} [{p.payload['title']}]\n{p.payload['text']}"
            for n, p in enumerate(points, 1)
        )
        reply = groq.chat.completions.create(
            model=GROQ_MODEL,
            temperature=0.2,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Excerpts:\n{context}\n\nDoubt: {doubt.question}",
                },
            ],
        )
    except Exception as e:
        print("ask failed:", e)
        raise HTTPException(502, "Answer service unavailable, try again")

    text = reply.choices[0].message.content.replace("**", "")
    match = re.search(r"SOURCE:\s*(\d+)", text)
    n = int(match.group(1)) if match else 0
    source = None
    if 1 <= n <= len(points):
        payload = points[n - 1].payload
        source = Source(title=payload["title"], url=payload["url"])
    return Answer(answer=text.split("SOURCE:")[0].strip(), source=source)