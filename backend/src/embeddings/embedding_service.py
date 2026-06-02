from .embedding_model import Embedding
from .client import Client
import numpy as np



class EmbeddingService:
    """
    Hanterar all embedding logik. Denna klass ska instansieras, den enda funktion som ska behöva kallas 
    efter det är embed_full_text(text:str)

      - 'recursive': Delar upp text efter naturliga avgränsare (stycken → meningar → ord).
                   Passar enkla frågor som inte kräver djup analys.
    - 'semantic':  Grupperar meningar baserat på semantisk likhet via cosine similarity.
                   Passar komplexa frågor och rapportanalys.
    - 'fixed':     Originalimplementationen, delar upp text i lika stora ordchunks.
                   Behålls för bakåtkompatibilitet.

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


# ── Fixed-size chunking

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
    
# ── Recursive chunking  ──────────────────────────────────────────
    def recursive_chunks(self, text: str, min_chunk_size: int = 200) -> list[str]:
        """
        Delar upp texten rekursivt efter naturliga avgränsare i prioritetsordning:
        stycken (\\n\\n) → meningar (. ) → ord ( ).
        Args:
            text: Texten som ska delas upp.
            min_chunk_size: Minsta antal tecken en chunk måste ha för att inte
                            slås ihop med nästa chunk.

        Returns:
            Lista med textsträngar (chunks).
        """
        if not text or not text.strip():
            return []
        
        # Prioritetsordning för avgränsare — prova stycken först, sedan meningar, sedan ord
        separators = ["\n\n", "\n", ". ", " "]

        def split_recursive(text: str, separators: list[str]) -> list[str]:
            # Basfall: inga fler avgränsare att prova, returnera texten som en chunk
            if not separators:
                return [text.strip()] if text.strip() else []

            separator = separators[0]
            remaining = separators[1:]

            # Dela upp texten med den aktuella avgränsaren
            parts = text.split(separator)

            # Filtrera bort tomma delar
            parts = [p.strip() for p in parts if p.strip()]

            if len(parts) <= 1:
                # Avgränsaren gav ingen uppdelning, prova nästa
                return split_recursive(text, remaining)

            chunks = []
            current = ""

            for part in parts:
                # Om den nuvarande samlade texten är tillräckligt stor, spara den
                if current and len(current) >= min_chunk_size:
                    chunks.append(current.strip())
                    current = part
                else:
                    # Annars slå ihop med nästa del
                    current = (current + separator + part).strip() if current else part

            
            if current.strip():
                chunks.append(current.strip())

            return chunks

        return split_recursive(text, separators)

 # ── Semantic chunking ──────────────────────────────────────────
    async def semantic_chunks(
        self,
        text: str,
        similarity_threshold: float = 0.75,
        min_chunk_sentences: int = 2
    ) -> list[str]:
        """
        Grupperar meningar baserat på semantisk likhet via cosine similarity.
        Meningar som handlar om samma sak hamnar i samma chunk.

        Args:
            text: Texten som ska delas upp.
            similarity_threshold: Hur lika två meningar måste vara för att
                                  hamna i samma chunk (0.0-1.0). Högre värde
                                  = striktare gruppering.
            min_chunk_sentences: Minsta antal meningar per chunk för att undvika
                                  alltför små chunks.

        Returns:
            Lista med textsträngar (chunks).
        """
        if not text or not text.strip():
            return []

        # Steg 1: Dela upp texten i meningar
        sentences = self._split_into_sentences(text)

        if len(sentences) <= min_chunk_sentences:
            # För kort text — returnera som en enda chunk
            return [text.strip()]

        # Steg 2: Skapa embeddings för varje enskild mening
        vectors = await self.client.embed_batch(sentences)

        # Steg 3: Gruppera meningar baserat på cosine similarity
        chunks = []
        current_group = [sentences[0]]
        current_vector = np.array(vectors[0])

        for i in range(1, len(sentences)):
            sentence_vector = np.array(vectors[i])

            # Beräkna cosine similarity mellan nuvarande mening och gruppens vektor
            similarity = self._cosine_similarity(current_vector, sentence_vector)

            if similarity >= similarity_threshold:
                # Meningen liknar den nuvarande gruppen — lägg till den
                current_group.append(sentences[i])
                # Uppdatera gruppens vektor som medelvärde av alla vektorer i gruppen
                current_vector = np.mean(
                    [np.array(vectors[j]) for j in range(i - len(current_group) + 1, i + 1)],
                    axis=0
                )
            else:
                # Meningen skiljer sig tillräckligt — spara nuvarande grupp och börja ny
                if len(current_group) >= min_chunk_sentences:
                    chunks.append(" ".join(current_group))
                else:
                    # Gruppen är för liten, slå ihop med nästa chunk istället
                    if chunks:
                        chunks[-1] += " " + " ".join(current_group)
                    else:
                        chunks.append(" ".join(current_group))

                current_group = [sentences[i]]
                current_vector = sentence_vector

        # Glöm inte den sista gruppen
        if current_group:
            if len(current_group) >= min_chunk_sentences:
                chunks.append(" ".join(current_group))
            elif chunks:
                chunks[-1] += " " + " ".join(current_group)
            else:
                chunks.append(" ".join(current_group))

        return chunks if chunks else [text.strip()]

# ── Helpers ───────────────────────────────────────────────────────────────

    def _split_into_sentences(self, text: str) -> list[str]:
        """
        Delar upp text i meningar baserat på meningsavslutande tecken.
    
        """
        import re
        # Dela vid punkt/frågetecken/utropstecken följt av mellanslag och stor bokstav
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-ZÅÄÖ])', text)
        return [s.strip() for s in sentences if s.strip()]

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Beräknar cosine similarity mellan två vektorer.
        Returnerar ett värde mellan 0.0 (helt olika) och 1.0 (identiska).
        """
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(np.dot(vec1, vec2) / (norm1 * norm2))


    async def create_embedding_batch(self, texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[Embedding]:
        embeddings = []
        batch_size = 100
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            vectors = await self.client.embed_batch(batch, task_type=task_type)

            for j, (text, vector) in enumerate(zip(batch, vectors)):
                embeddings.append(Embedding(
                    text=text,
                    vector=vector,
                    model_name=self.client.model_name,
                    chunk_index=i + j
                ))
        return embeddings
        

    
    async def embed_full_text(self, text: str, chunking_strategy: str = "recursive", task_type: str = "RETRIEVAL_DOCUMENT") -> list[Embedding]:
        """
        Huvudmetoden — delar upp text och skapar embeddings.

        Args:
            text: Texten som ska embeddes.
            chunking_strategy: Chunkingstrategi att använda:
                - 'recursive': För enkla/direkta frågor (standard)
                - 'semantic':  För komplex rapportanalys
                - 'fixed':     Original fixed-size (bakåtkompatibilitet)

        Returns:
            Lista med Embedding-objekt, ett per chunk.
        """
        if chunking_strategy == "semantic":
            chunks = await self.semantic_chunks(text)
        elif chunking_strategy == "fixed":
            chunks = self.create_chunks(text)
        else:
            # Standard: recursive chunking
            chunks = self.recursive_chunks(text)
        print(f"DEBUG: {len(chunks)} chunks skapade")
        return await self.create_embedding_batch(chunks, task_type=task_type)