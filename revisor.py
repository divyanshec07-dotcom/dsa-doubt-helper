"""Ask a DSA doubt, get a Hinglish answer from the playlist with video links.

Run: uv run revisor.py   (run ingest.py first)
"""
import os
import re

from dotenv import load_dotenv
from groq import Groq
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

load_dotenv()
qdrant = QdrantClient(
    url=os.getenv("QDRANT_URL"), api_key=os.getenv("QDRANT_API_KEY")
)
groq = Groq(api_key=os.getenv("GROQ_API_KEY"))
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
embedder = SentenceTransformer("intfloat/multilingual-e5-small")

SYSTEM_PROMPT = """You are a DSA revision helper for students.
Answer in simple Hinglish written in Roman (English) letters, never Devanagari.
Use only the video excerpts given. They are auto-captions, so they may have
small mistakes. If the answer is not in them, say
"Ye abhi videos mein nahi mila" and do not guess.
Keep it short, in plain text without Markdown. Do not write any links.
On the last line write SOURCE: <number of the excerpt that has the answer>,
or SOURCE: 0 if none has it."""


def answer(question):
    query = embedder.encode("query: " + question, normalize_embeddings=True)
    points = qdrant.query_points(
        collection_name="dsa_videos", query=query.tolist(), limit=5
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
                "content": f"Excerpts:\n{context}\n\nDoubt: {question}",
            },
        ],
    )
    text = reply.choices[0].message.content.replace("**", "")
    match = re.search(r"SOURCE:\s*(\d+)", text)
    print("\n" + text.split("SOURCE:")[0].strip())

    n = int(match.group(1)) if match else 0
    if 1 <= n <= len(points):
        print("\nVideo mein yahan dekho:", points[n - 1].payload["url"])


while True:
    question = input("\nApna doubt likho (exit to quit): ").strip()
    if question.lower() == "exit":
        break
    if question:
        answer(question)