import json
import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from src.embeddings.client import Client
from src.embeddings.embedding_service import EmbeddingService
from src.models.retrieval import RetrievalService

# ── Konfiguration ──────────────────────────────────────────
MODEL_NAME = "qwen3-embedding:4b"   
CHUNK_SIZE = 100                     # krävs av EmbeddingService, används ej för förchunkade filer
OVERLAP = 10                         # samma som ovan
COURSMATERIAL_PATH = Path(__file__).resolve().parents[3] / "coursmaterial"

# ── Hjälpfunktioner ─────────────────────────────────────────
def load_json(path: Path) -> dict:
    """Läser och returnerar innehållet i en JSON-fil."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def get_chunks_from_file(data: dict) -> list[dict]:
    """Hämtar de färdiga chunksen från en föreläsnings- eller rapport-JSON-fil."""
    return data.get("chunks", [])

# ── Kärn-ingestionslogik ─────────────────────────────────────
async def ingest_file(
    file_path: Path,
    source: str,
    title: str,
    embedding_service: EmbeddingService,
    retrieval_service: RetrievalService
):
    """
    Hanterar ingestionen av en enskild JSON-fil.
    Läser chunks, skapar embeddings och laddar upp till Pinecone.
    """
    data = load_json(file_path)
    chunks = get_chunks_from_file(data)

    if not chunks:
        print(f"Inga chunks hittades i {file_path.name}, hoppar över.")
        return

    print(f"Ingesterar '{title}' ({len(chunks)} chunks)...")

    # Skapa embeddings för alla chunks i filen
    texts = [chunk["text"] for chunk in chunks]
    embeddings = await embedding_service.create_embedding_batch(texts)

    # Bygg upp vektorer med metadata för Pinecone
    vectors = []
    for chunk, embedding in zip(chunks, embeddings):
        vectors.append({
            "id": chunk["chunkId"],
            "values": embedding.vector,
            "metadata": {
                "text": chunk["text"],
                "chunkId": chunk["chunkId"],
                "title": title,
                "source": source,
                "file": file_path.name
            }
        })

    # Ladda upp i omgångar om 50 för att hålla oss inom Pinecones gränser
    batch_size = 50
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i:i + batch_size]

        # TODO: Ersätt det direkta anropet nedan med retrieval_service.storeEmbedding()
        # när SCRUM-29 är implementerat. Ska se ut ungefär så här:
        #
        #   for vector in batch:
        #       retrieval_service.storeEmbedding(
        #           document={"text": vector["metadata"]["text"], ...},
        #           vector=vector["values"]
        #       )
        #
        retrieval_service.index.upsert(vectors=batch)
        print(f"Laddade upp chunks {i+1}–{min(i+batch_size, len(vectors))}")

async def ingest_lectures(
    embedding_service: EmbeddingService,
    retrieval_service: RetrievalService
):
    """Ingesterar alla föreläsningsfiler från lectures/index.json."""
    print("\n Startar ingestion av föreläsningar...")
    index_path = COURSMATERIAL_PATH / "lectures" / "index.json"
    index_data = load_json(index_path)

    for lecture in index_data["lectures"]:
        file_path = COURSMATERIAL_PATH / lecture["path"]
        if not file_path.exists():
            print(f" Filen hittades inte: {file_path}, hoppar över.")
            continue
        await ingest_file(
            file_path=file_path,
            source="lecture",
            title=lecture["title"],
            embedding_service=embedding_service,
            retrieval_service=retrieval_service
        )

async def ingest_reports(
    embedding_service: EmbeddingService,
    retrieval_service: RetrievalService
):
    """Ingesterar alla rapportfiler från report/index.json."""
    print("\n Startar ingestion av rapportmaterial...")
    index_path = COURSMATERIAL_PATH / "report" / "index.json"
    index_data = load_json(index_path)

    for doc in index_data["documents"]:
        file_path = COURSMATERIAL_PATH / doc["path"]
        if not file_path.exists():
            print(f"  Filen hittades inte: {file_path}, hoppar över.")
            continue
        await ingest_file(
            file_path=file_path,
            source="report",
            title=doc["title"],
            embedding_service=embedding_service,
            retrieval_service=retrieval_service
        )

# ── Huvudfunktion ─────────────────────────────────────────────
async def main():
    """
    Huvudfunktion som initierar alla tjänster och kör hela ingestionspipelinen
    för både föreläsningar och rapportmaterial.
    """
    print(" Initierar tjänster...")
    client = Client(model_name=MODEL_NAME)
    embedding_service = EmbeddingService(client=client, chunk_size=CHUNK_SIZE, overlap=OVERLAP)
    retrieval_service = RetrievalService()  # skapar Pinecone-index automatiskt om det inte finns

    await ingest_lectures(embedding_service, retrieval_service)
    await ingest_reports(embedding_service, retrieval_service)

    print("\n Ingestion klar. Allt kursmaterial finns nu i Pinecone.")

if __name__ == "__main__":
    asyncio.run(main())