"""Embed transcripts.jsonl into Qdrant, then run one test search.

Run: uv run ingest.py
"""
import json
import os

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from fastembed import TextEmbedding

COLLECTION_NAME = "dsa_videos_bge"
MODEL_NAME = "BAAI/bge-small-en-v1.5"  # 384 dimensions, light

load_dotenv()
client = QdrantClient(
    url=os.getenv("QDRANT_URL"), api_key=os.getenv("QDRANT_API_KEY")
)
model = TextEmbedding(MODEL_NAME, cache_dir="models")

with open("transcripts.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]

print(f"Embedding {len(rows)} chunks, please wait...")
vectors = list(model.embed([r["text"] for r in rows], batch_size=32))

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

question = "how to detect a negative cycle in Bellman-Ford"
query = next(iter(model.query_embed(question)))
results = client.query_points(
    collection_name=COLLECTION_NAME, query=query.tolist(), limit=3
)

print(f"\nTest question: {question}")
for point in results.points:
    print(f"\n{point.score:.2f}  {point.payload['url']}")
    print(point.payload["text"][:200])