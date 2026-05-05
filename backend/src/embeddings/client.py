from google import genai
from google.genai import types


class Client:
    """
    Hanterar API anropet till Gemini embedding-modellen.
    Behåller samma interface som tidigare Ollama-klienten så att
    EmbeddingService inte behöver ändras.

    Input: modell namn (string), ex.v. "gemini-embedding-001"
    """
    def __init__(self, model_name: str = "gemini-embedding-001"):
        self.model_name = model_name
        # API-nyckel läses automatiskt från GEMINI_API_KEY eller GOOGLE_API_KEY
        self._client = genai.Client()

    async def embed_batch(
        self,
        texts: list[str],
        task_type: str = "RETRIEVAL_DOCUMENT",
    ) -> list[list[float]]:
        if not texts:
            return []

        response = await self._client.aio.models.embed_content(
            model=self.model_name,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        return [emb.values for emb in response.embeddings]