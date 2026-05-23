# scripts/migrate_to_gemini.py
import asyncio
import os

from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec

from embeddings.client import Client

load_dotenv()

OLD_INDEX = "ai-rapportaterkoppling"
NEW_INDEX = "ai-rapportaterkoppling-gemini"
NEW_DIMENSION = 3072
GEMINI_MODEL = "gemini-embedding-001"

PINECONE_BATCH = 100   # max per upsert
GEMINI_BATCH = 50      # rimligt för rate limits


async def main():
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

    # 1. Skapa nytt index om det saknas
    existing = [i.name for i in pc.list_indexes()]
    if NEW_INDEX not in existing:
        pc.create_index(
            name=NEW_INDEX,
            dimension=NEW_DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
        print(f"Skapade nytt index '{NEW_INDEX}' ({NEW_DIMENSION} dims)")

    old_index = pc.Index(OLD_INDEX)
    new_index = pc.Index(NEW_INDEX)
    client = Client(model_name=GEMINI_MODEL)

    # 2. Lista alla IDs i det gamla indexet
    all_ids = []
    for ids_batch in old_index.list():
        all_ids.extend(ids_batch)
    print(f"Hittade {len(all_ids)} vektorer att migrera")

    # 3. Bearbeta i batcher
    migrated = 0
    for i in range(0, len(all_ids), GEMINI_BATCH):
        id_batch = all_ids[i : i + GEMINI_BATCH]

        # Hämta records med metadata
        fetch_result = old_index.fetch(ids=id_batch)
        records = fetch_result.vectors  # dict: id → record

        # Behåll bara de som har text
        items = [
            (vid, rec) for vid, rec in records.items()
            if rec.metadata and rec.metadata.get("text")
        ]
        if not items:
            continue

        texts = [rec.metadata["text"] for _, rec in items]

        # Embedda med Gemini (default RETRIEVAL_DOCUMENT är rätt här)
        new_vectors = await client.embed_batch(texts)

        # Bygg upsert-payload med uppdaterat model-fält
        upsert_data = []
        for (vid, rec), new_vec in zip(items, new_vectors):
            new_metadata = dict(rec.metadata)
            new_metadata["model"] = GEMINI_MODEL
            upsert_data.append({
                "id": vid,
                "values": new_vec,
                "metadata": new_metadata,
            })

        # Skriv till nya indexet i Pinecone-batcher
        for j in range(0, len(upsert_data), PINECONE_BATCH):
            new_index.upsert(vectors=upsert_data[j : j + PINECONE_BATCH])

        migrated += len(items)
        print(f"  {migrated}/{len(all_ids)}")

        # Lite paus mot rate limits
        await asyncio.sleep(0.3)

    print(f"\nKlart! {migrated} vektorer migrerade till '{NEW_INDEX}'")


if __name__ == "__main__":
    asyncio.run(main())