import pytest

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.embeddings.client import Client
from src.embeddings.embedding_model import Embedding
from src.embeddings.embedding_service import EmbeddingService


@pytest.fixture
def mock_client():
    client = MagicMock(spec=Client)
    client.model_name = "test-model"
    client.embed_batch = AsyncMock()
    return client


@pytest.fixture
def service(mock_client):
    return EmbeddingService(client=mock_client, chunk_size=10, overlap=2)




class TestClient:
    @pytest.mark.asyncio
    async def test_embed_batch_calls_ollama_and_returns_embeddings(self):
        fake_embeddings = [[0.1, 0.2], [0.3, 0.4]]
        mock_response = MagicMock()
        mock_response.embeddings = fake_embeddings
        
        with patch("ollama.AsyncClient.embed", new=AsyncMock(return_value=mock_response)):
            client = Client("nomic-embed")
            result = await client.embed_batch(["hello", "world"])
        
        assert result == fake_embeddings



class TestEmbeddingServiceInit:
    def test_raises_when_overlap_equals_chunk_size(self, mock_client):
        with pytest.raises(ValueError, match="overlap must be smaller than chunk_size"):
            EmbeddingService(mock_client, chunk_size=10, overlap=10)

    def test_raises_when_overlap_exceeds_chunk_size(self, mock_client):
        with pytest.raises(ValueError, match="overlap must be smaller than chunk_size"):
            EmbeddingService(mock_client, chunk_size=10, overlap=15)

    def test_zero_overlap_is_valid(self, mock_client):
        svc = EmbeddingService(mock_client, chunk_size=10, overlap=0)
        assert svc.overlap == 0
    def test_neg_initiation(self, mock_client):
        with pytest.raises(ValueError, match="chunk size has to be >0 and overlap has to be >= 0"):
            EmbeddingService(mock_client,chunk_size=0,overlap=-1)
            EmbeddingService(mock_client,chunk_size=-1,overlap=-2)




class TestCreateChunks:
    def test_short_text_returns_single_chunk(self, service):
        # Färre ord än chunk_size → en chunk
        text = "hello world"
        chunks = service.create_chunks(text)
        assert chunks == ["hello world"]

    def test_exact_chunk_size_returns_single_chunk(self, service):
        # Exakt 10 ord → en chunk
        text = " ".join(["word"] * 10)
        chunks = service.create_chunks(text)
        assert len(chunks) == 1

    def test_chunks_have_correct_word_count(self, service):
        # Alla chunks utom sista ska ha chunk_size antal ord
        text = " ".join(["word"] * 35)
        chunks = service.create_chunks(text)
        for chunk in chunks[:-1]:
            assert len(chunk.split()) == service.chunk_size

    def test_overlap_is_present_between_consecutive_chunks(self, service):
        # chunk_size=10, overlap=2 → sista 2 orden i chunk N == första 2 orden i chunk N+1
        text = " ".join([f"w{i}" for i in range(30)])
        chunks = service.create_chunks(text)
        for i in range(len(chunks) - 1):
            last_words = chunks[i].split()[-service.overlap:]
            first_words = chunks[i + 1].split()[: service.overlap]
            assert last_words == first_words

    def test_empty_text_returns_empty_list(self, service):
        assert service.create_chunks("") == []

    def test_correct_number_of_chunks(self, service):
        # chunk_size=10, overlap=2, step=8; 26 ord → starts: 0,8,16 → 3 chunks
        text = " ".join(["word"] * 26)
        chunks = service.create_chunks(text)
        assert len(chunks) == 3


class TestEmbedFullText:
    @pytest.mark.asyncio
    async def test_produces_one_embedding_per_chunk(self, service, mock_client):
        text = " ".join([f"w{i}" for i in range(26)])  # 3 chunks med chunk_size=10, overlap=2
        mock_client.embed_batch.return_value = [[float(i)] for i in range(3)]
        result = await service.embed_full_text(text, chunking_strategy="fixed")
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_embedding_texts_match_chunks(self, service, mock_client):
        text = " ".join([f"w{i}" for i in range(26)])
        chunks = service.create_chunks(text)
        mock_client.embed_batch.return_value = [[float(i)] for i in range(len(chunks))]
        result = await service.embed_full_text(text, chunking_strategy="fixed")
        assert [e.text for e in result] == chunks

    @pytest.mark.asyncio
    async def test_chunk_indices_are_sequential(self, service, mock_client):
        text = " ".join([f"w{i}" for i in range(26)])
        chunks = service.create_chunks(text)
        mock_client.embed_batch.return_value = [[0.0]] * len(chunks)
        result = await service.embed_full_text(text, chunking_strategy="fixed")
        assert [e.chunk_index for e in result] == list(range(len(chunks)))


class TestRecursiveChunks:
    def test_empty_text_returns_empty_list(self, service):
        """Tom text ska returnera en tom lista."""
        assert service.recursive_chunks("") == []

    def test_whitespace_only_returns_empty_list(self, service):
        """Enbart mellanslag ska returnera en tom lista."""
        assert service.recursive_chunks("   ") == []

    def test_short_text_returns_single_chunk(self, service):
        """Kort text under min_chunk_size ska returnera en enda chunk."""
        text = "Hej världen"
        chunks = service.recursive_chunks(text, min_chunk_size=50)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_splits_on_double_newline(self, service):
        """Text med styckebrytningar ska delas vid \\n\\n."""
        text = "Första stycket med tillräckligt med text för att vara en chunk.\n\nAndra stycket med tillräckligt med text för att vara en chunk."
        chunks = service.recursive_chunks(text, min_chunk_size=10)
        assert len(chunks) == 2

    def test_splits_on_sentence(self, service):
        """Text utan styckebrytningar ska delas vid meningsgränser."""
        text = "Första meningen är tillräckligt lång. Andra meningen är också tillräckligt lång för en chunk."
        chunks = service.recursive_chunks(text, min_chunk_size=10)
        assert len(chunks) >= 1

    def test_returns_list_of_strings(self, service):
        """Resultatet ska alltid vara en lista med strängar."""
        text = "En text med flera stycken.\n\nAndra stycket här.\n\nTredje stycket till sist."
        chunks = service.recursive_chunks(text, min_chunk_size=5)
        assert all(isinstance(c, str) for c in chunks)

    def test_no_empty_chunks(self, service):
        """Inga tomma chunks ska returneras."""
        text = "Första stycket.\n\nAndra stycket.\n\nTredje stycket."
        chunks = service.recursive_chunks(text, min_chunk_size=5)
        assert all(len(c.strip()) > 0 for c in chunks)


class TestSemanticChunks:
    @pytest.mark.asyncio
    async def test_empty_text_returns_empty_list(self, service):
        """Tom text ska returnera en tom lista."""
        result = await service.semantic_chunks("")
        assert result == []

    @pytest.mark.asyncio
    async def test_short_text_returns_single_chunk(self, service, mock_client):
        """
        Text med färre meningar än min_chunk_sentences ska returneras som en enda chunk
        utan att embed_batch anropas.
        """
        text = "En kort mening."
        result = await service.semantic_chunks(text, min_chunk_sentences=2)
        assert result == [text]
        mock_client.embed_batch.assert_not_called()

    @pytest.mark.asyncio
    async def test_similar_sentences_grouped_together(self, service, mock_client):
        """
        Meningar med hög cosine similarity ska hamna i samma chunk.
        Simulerar att alla meningar är identiska (similarity = 1.0).
        """
        sentences = [
            "Rapporten handlar om klimatförändringar.",
            "Klimatförändringar påverkar hela världen.",
            "Forskare studerar klimatets utveckling.",
        ]
        text = " ".join(sentences)

        # Simulera identiska vektorer → similarity = 1.0 → alla hamnar i samma chunk
        mock_client.embed_batch.return_value = [[1.0, 0.0, 0.0]] * len(sentences)

        result = await service.semantic_chunks(
            text,
            similarity_threshold=0.75,
            min_chunk_sentences=1
        )
        # Alla meningar är lika → ska hamna i en chunk
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_different_sentences_split_into_chunks(self, service, mock_client):
        """
        Meningar med låg cosine similarity ska delas upp i separata chunks.
        Simulerar ortogonala vektorer (similarity = 0.0).
        """
        sentences = [
            "Rapporten handlar om klimatförändringar.",
            "Matlagning är en konst som kräver övning.",
            "Rymden är oändligt stor och fascinerande.",
            "Sportfiske är populärt på sommaren.",
        ]
        text = " ".join(sentences)

        # Simulera ortogonala vektorer → similarity = 0.0 → varje mening blir egen chunk
        mock_client.embed_batch.return_value = [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]

        result = await service.semantic_chunks(
            text,
            similarity_threshold=0.75,
            min_chunk_sentences=1
        )
        assert len(result) > 1

    @pytest.mark.asyncio
    async def test_returns_list_of_strings(self, service, mock_client):
        """Resultatet ska alltid vara en lista med strängar."""
        text = "Första meningen. Andra meningen. Tredje meningen."
        mock_client.embed_batch.return_value = [[1.0, 0.0]] * 3
        result = await service.semantic_chunks(text, min_chunk_sentences=1)
        assert all(isinstance(c, str) for c in result)