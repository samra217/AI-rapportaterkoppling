import ollama

class Client:
    """
    Hanterar API anropet till Ollama modellen enbart. Detta gör det utbytbart ifall vi vill designa 
    en annan klient som anropar en extern API

    Input: modell namn (string), ex.v. "Qwen3-embedding:4B"
    """
    def __init__(self, model_name: str):
        self.model_name = model_name

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            response = await ollama.AsyncClient().embeddings(
                model=self.model_name,
                prompt=text
            )
            vectors.append(response["embedding"])
        return vectors