import pytest
from unittest.mock import MagicMock, patch


# =============================================================================
# Fixa collection med korrekt dimension
# Testar att Pinecone-indexet skapas med rätt vektordimension (2560)
# som matchar Qwen3-Embedding-4B modellen som används i projektet.
# =============================================================================

def test_index_created_with_correct_dimension():
    """
    Verifierar att indexet skapas med dimension 2560.
    Detta är kritiskt eftersom dimensionen måste matcha exakt med
    embeddingmodellen (Qwen3-Embedding-4B).
    Fel dimension skulle göra det omöjligt att lagra
    eller söka efter embeddings i databasen.
    """
    with patch("models.retrieval.Pinecone") as MockPinecone:
        # Simulerar en tom Pinecone-instans utan befintliga index
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc
        mock_pc.list_indexes.return_value = []

        from models.retrieval import RetrievalService
        RetrievalService()

        # Kontrollerar att create_index anropades med rätt dimension
        mock_pc.create_index.assert_called_once()
        call_kwargs = mock_pc.create_index.call_args.kwargs
        assert call_kwargs["dimension"] == 2560


def test_index_not_recreated_if_exists():
    """
    Verifierar att ett redan existerande index inte skapas om.
    Detta är viktigt för att undvika att radera befintlig data i
    produktionsmiljön varje gång applikationen startas om.
    RetrievalService ska istället ansluta till det befintliga indexet.
    """
    with patch("models.retrieval.Pinecone") as MockPinecone:
        # Simulerar att indexet redan finns i Pinecone
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc

        mock_index = MagicMock()
        mock_index.name = "ai-rapportaterkoppling"
        mock_pc.list_indexes.return_value = [mock_index]

        from models.retrieval import RetrievalService
        RetrievalService()

        # Kontrollerar att create_index inte anropades eftersom indexet redan finns
        mock_pc.create_index.assert_not_called()


# =============================================================================
# Konfigurera index med cosine similarity
# Testar att Pinecone-indexet konfigureras med cosine similarity som
# avståndsmått. Cosine similarity är det rekommenderade måttet för
# textsemantik eftersom det mäter vinkeln mellan vektorer snarare
# än det absoluta avståndet, vilket ger bättre resultat vid
# semantisk sökning i rapporttexter.
# =============================================================================

def test_index_configured_with_cosine_similarity():
    """
    Verifierar att indexet använder cosine similarity som avståndsmått.
    Detta är avgörande för kvaliteten på RAG-systemets kontexthämtning —
    cosine similarity hittar semantiskt liknande textstycken även om
    de använder olika ord för att beskriva samma koncept.
    """
    with patch("models.retrieval.Pinecone") as MockPinecone:
        # Simulerar en tom Pinecone-instans utan befintliga index
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc
        mock_pc.list_indexes.return_value = []

        from models.retrieval import RetrievalService
        RetrievalService()

        # Kontrollerar att metric är satt till cosine och inte t.ex. euclidean
        call_kwargs = mock_pc.create_index.call_args.kwargs
        assert call_kwargs["metric"] == "cosine"


def test_index_name_is_correct():
    """
    Verifierar att indexet skapas med rätt namn.
    Namnet måste vara konsekvent i hela applikationen eftersom både
    RetrievalService och framtida tjänster (SCRUM-29, SCRUM-30)
    ansluter till indexet via detta namn.
    """
    with patch("models.retrieval.Pinecone") as MockPinecone:
        # Simulerar en tom Pinecone-instans utan befintliga index
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc
        mock_pc.list_indexes.return_value = []

        from models.retrieval import RetrievalService
        RetrievalService()

        # Kontrollerar att indexnamnet matchar det förväntade projektnamnet
        call_kwargs = mock_pc.create_index.call_args.kwargs
        assert call_kwargs["name"] == "ai-rapportaterkoppling"