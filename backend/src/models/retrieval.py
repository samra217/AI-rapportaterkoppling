import os
from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv
from src.embeddings.embedding_model import Embedding

load_dotenv()

INDEX_NAME = "ai-rapportaterkoppling"
DIMENSION = 2560  # Qwen3-Embedding-4B. Kanske behöver ändras beroende på modellens storlek
METRIC = "cosine"  # cosine similarity


"""
RetrievalService hanterar kommunikation med Pinecone vektordatabas.

- Skapar ett index med korrekt dimension (SCRUM-26)
- Konfigurerar indexet med cosine similarity (SCRUM-27)
- Exponerar metoder för att lagra och söka embeddings (används av SCRUM-29 och SCRUM-30)
"""
class RetrievalService:
    def __init__(self):
        api_key = os.getenv("PINECONE_API_KEY")
        if not api_key:
            raise ValueError("PINECONE_API_KEY saknas i .env filen")
        
        # Initiera Pinecone klient
        self.pc = Pinecone(api_key=api_key)
        
        # Skapa index om det inte redan finns 
        self._initialize_index()

    def _initialize_index(self):
        """
        Skapar Pinecone index med korrekt dimension och cosine similarity.
        Om indexet redan finns så skapas det inte igen.
        """
        existing_indexes = [i.name for i in self.pc.list_indexes()]

        if INDEX_NAME not in existing_indexes:
            self.pc.create_index(
                name=INDEX_NAME,
                dimension=DIMENSION,       # korrekt dimension för Qwen3-Embedding-4B
                metric=METRIC,             # cosine similarity
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"
                )
            )
            print(f"Index '{INDEX_NAME}' skapat med dimension={DIMENSION}, metric={METRIC}")
        else:
            print(f"Index '{INDEX_NAME}' finns redan, ansluter...")

        self.index = self.pc.Index(INDEX_NAME)
        print(f"Ansluten till index: {INDEX_NAME}")

    

    def retrieve_similar(self, embedding : Embedding, top_k:int=5):
        #metadata kan vara tillexempel vilket betyg texten hade, vilken kurs, vilken powerpoint, osv osv
        results = self.index.query(
            vector=embedding.vector,
            top_k=top_k,
            include_metadata=True
        )

        return results
    
    def store_embedding(self, id :str, embedding : Embedding, metadata:dict = None):
        #Debug metadata från embeddingmodellen, samt kan ny metadata läggas till, men behövs inte
        full_metadata = {
            "text": embedding.text,
            "model":embedding.model_name,
            "chunk_index": embedding.chunk_index
        }
        if metadata:
            full_metadata.update(metadata)

        self.index.upsert([{
            "id": id,
            "values": embedding.vector,
            "metadata": full_metadata
        }])