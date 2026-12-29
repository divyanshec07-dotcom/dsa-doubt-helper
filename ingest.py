"""Embed transcripts.jsonl into Qdrant, then run one test search.

Run: uv run ingest.py
"""
import json
import os

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

COLLECTION_NAME = "dsa_videos"
MODEL_NAME = "intfloat/multilingual-e5-small"  # 384 dimensions

load_dotenv()
client = QdrantClient(
    url=os.getenv("QDRANT_URL"), api_key=os.getenv("QDRANT_API_KEY")
)
model = SentenceTransformer(MODEL_NAME)

with open("transcripts.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]

# e5 models expect "passage: " on stored text and "query: " on questions
vectors = model.encode(
    ["passage: " + r["text"] for r in rows],
    normalize_embeddings=True,
    show_progress_bar=True,
)

# Rebuild only this project's collection
if client.collection_exists(COLLECTION_NAME):
    client.delete_collection(COLLECTION_NAME)
client.create_collection(
    collection_name=COLLECTION_NAME,
    vectors_config=VectorParams(size=384, distance=Distance.COSINE),
)
client.upload_points(
    collection_name=COLLECTION_NAME,
    points=[
        PointStruct(id=i, vector=v.tolist(), payload=r)
        for i, (v, r) in enumerate(zip(vectors, rows))
    ],
    wait=True,
)
print(f"Stored {len(rows)} chunks")

question = "sheet mein kitne patterns hain?"
query = model.encode("query: " + question, normalize_embeddings=True)
results = client.query_points(
    collection_name=COLLECTION_NAME, query=query.tolist(), limit=3
)

print(f"\nTest question: {question}")
for point in results.points:
    print(f"\n{point.score:.2f}  {point.payload['url']}")
    print(point.payload["text"][:200])