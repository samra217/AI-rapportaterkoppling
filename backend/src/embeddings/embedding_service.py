from src.embeddings.embedding_model import Embedding
from src.embeddings.client import Client


class EmbeddingService:
    """
    Hanterar all embedding logik. Denna klass ska instansieras, den enda funktion som ska behöva kallas 
    efter det är embed_full_text(text:str)

    Inputs:
        client - API klienten
        chunk_size - Hur många ord ska vara i varje chunk
        overlap - hur mycket ska chunksen överlappa
    """


    def __init__(self, client : Client, chunk_size: int, overlap:int): 
        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")
        if chunk_size <= 0 or overlap < 0:
            raise ValueError("chunk size has to be >0 and overlap has to be >= 0")
        self.client = client
        self.chunk_size = chunk_size
        self.overlap = overlap




    def create_chunks(self, text: str) -> list[str]:
        """
        Splittar upp texten i ord, skapar self.chunk_size stora chunks av de orden. Returnerar en lista med
        dessa str chunks.
        """

        if not text:
            return []
        words = text.split()
        chunks = []
        start = 0
        step = self.chunk_size - self.overlap
        while True:
            end = start + self.chunk_size
            chunk_words = words[start:end]
            chunks.append(" ".join(chunk_words))
            if end >= len(words):
                break
            start += step
        return chunks

    async def create_embedding_batch(self, texts: list[str]) -> list[Embedding]:
        

        vectors = await self.client.embed_batch(texts)

        embeddings = [
            Embedding(
                text=text,
                vector=vector,
                model_name=self.client.model_name,
                chunk_index=i
            )
            for i, (text, vector) in enumerate(zip(texts, vectors))
        ]

        return embeddings

    
    async def embed_full_text(self,text:str) -> list[Embedding]:
        chunks = self.create_chunks(text)
        return await self.create_embedding_batch(chunks)