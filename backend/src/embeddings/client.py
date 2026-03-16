import ollama

class Client:
    """
    Hanterar API anropet till Ollama modellen enbart. Detta gör det utbytbart ifall vi vill designa 
    en annan klient som anropar en extern API

    Input: modell namn (string), ex.v. "Qwen3-embedding:4B"
    """
    def __init__(self, model_name : str):
        self.model_name = model_name

    
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        # Ollama's embeddings()-anrop stödjer endast en sträng i taget via "prompt"-fältet.
        # Det går inte att skicka en lista direkt, då kastas ett typfel från Ollama's API.
        # Därför loopar vi över varje text individuellt och samlar resultaten i en lista.
        vectors = []
        for text in texts:
            response = await ollama.AsyncClient().embeddings(
                model=self.model_name,
                prompt=text  # måste vara en enskild sträng, inte en lista
            )
            # Notera: enkelt anrop returnerar "embedding" (singular),
            # inte "embeddings" som batch-anropet förväntade sig
            vectors.append(response["embedding"])
        return vectors