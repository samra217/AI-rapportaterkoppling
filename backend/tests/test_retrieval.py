import pytest
from unittest.mock import MagicMock, patch
from src.models.retrieval import RetrievalService


def test_index_created_with_correct_dimension():
    with patch("src.models.retrieval.Pinecone") as MockPinecone:
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc
        mock_pc.list_indexes.return_value = []

        RetrievalService()

        mock_pc.create_index.assert_called_once()
        call_kwargs = mock_pc.create_index.call_args.kwargs
        assert call_kwargs["dimension"] == 3072


def test_index_not_recreated_if_exists():
    with patch("src.models.retrieval.Pinecone") as MockPinecone:
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc
        mock_index = MagicMock()
        mock_index.name = "ai-rapportaterkoppling-gemini"
        mock_pc.list_indexes.return_value = [mock_index]

        RetrievalService()

        mock_pc.create_index.assert_not_called()


def test_index_configured_with_cosine_similarity():
    with patch("src.models.retrieval.Pinecone") as MockPinecone:
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc
        mock_pc.list_indexes.return_value = []

        RetrievalService()

        call_kwargs = mock_pc.create_index.call_args.kwargs
        assert call_kwargs["metric"] == "cosine"


def test_index_name_is_correct():
    with patch("src.models.retrieval.Pinecone") as MockPinecone:
        mock_pc = MagicMock()
        MockPinecone.return_value = mock_pc
        mock_pc.list_indexes.return_value = []

        RetrievalService()

        call_kwargs = mock_pc.create_index.call_args.kwargs
        assert call_kwargs["name"] == "ai-rapportaterkoppling-gemini"