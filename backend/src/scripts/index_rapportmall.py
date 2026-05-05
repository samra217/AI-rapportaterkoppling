# scripts/index_rapportmall.py
import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pinecone import Pinecone

from src.embeddings.client import Client

load_dotenv()

INDEX_NAME = "ai-rapportaterkoppling-gemini"
GEMINI_MODEL = "gemini-embedding-001"
JSON_PATH = Path("data/rapportmall_individuell_rapport.json")

PINECONE_BATCH = 100
GEMINI_BATCH = 50


def build_metadata(chunk: dict) -> dict:
    """
    Bygger Pinecone-kompatibel metadata från ett chunk-objekt.
    Pinecone stödjer endast str, int, float, bool eller list[str] som värden.
    """
    md = {
        "text": chunk["text"],
        "title": chunk.get("title", ""),
        "documentId": chunk.get("documentId", ""),
        "scope": chunk.get("scope", ""),
        "model": GEMINI_MODEL,
    }

    if chunk.get("sectionId"):
        md["sectionId"] = chunk["sectionId"]

    if chunk.get("sourcePaths"):
        md["sourcePaths"] = chunk["sourcePaths"]

    # Platta ut nested metadata så Pinecone klarar av att lagra det
    for key, value in chunk.get("metadata", {}).items():
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            md[key] = value
        elif isinstance(value, list):
            md[key] = [str(v) for v in value]
        # dict/None hoppas över — ovanligt men säkrast

    return md


async def main():
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index = pc.Index(INDEX_NAME)
    client = Client(model_name=GEMINI_MODEL)

    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    chunks = data["chunks"]
    print(f"Indexerar {len(chunks)} chunks från {JSON_PATH.name}")

    indexed = 0
    for i in range(0, len(chunks), GEMINI_BATCH):
        batch = chunks[i : i + GEMINI_BATCH]
        texts = [c["text"] for c in batch]

        # Embedda med Gemini (default RETRIEVAL_DOCUMENT är rätt här)
        vectors = await client.embed_batch(texts)

        upsert_data = [
            {
                "id": chunk["chunkId"],
                "values": vec,
                "metadata": build_metadata(chunk),
            }
            for chunk, vec in zip(batch, vectors)
        ]

        # Pinecones upsert tar max 100 åt gången
        for j in range(0, len(upsert_data), PINECONE_BATCH):
            index.upsert(vectors=upsert_data[j : j + PINECONE_BATCH])

        indexed += len(batch)
        print(f"  {indexed}/{len(chunks)}")
        await asyncio.sleep(0.3)

    print(f"\nKlart! {indexed} chunks indexerade i '{INDEX_NAME}'")


if __name__ == "__main__":
    asyncio.run(main())