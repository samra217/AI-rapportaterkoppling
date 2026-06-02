import pytest
from src.models.prompt_model.base import PromptBuilder
from src.models.prompt_model.feedback import SYSTEM_PROMPTS


@pytest.fixture
def builder():
    return PromptBuilder(SYSTEM_PROMPTS)


def test_get_system_prompt_with_context(builder):
    prompt = builder.get_system_prompt("general", ["Detta är en testchunk."])
    assert "Detta är en testchunk." in prompt
    assert "KONTEXT" in prompt



def test_get_system_prompt_unknown_type_raises(builder):
    with pytest.raises(KeyError):
        builder.get_system_prompt("okänd_typ", [])


def test_get_system_prompt_returns_string(builder):
    prompt = builder.get_system_prompt("general", [])
    assert isinstance(prompt, str)
    assert len(prompt) > 0