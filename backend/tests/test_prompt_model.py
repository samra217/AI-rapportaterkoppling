from src.models.prompt_model.base import PromptBuilder
from src.models.prompt_model.feedback import SYSTEM_PROMPTS

builder = PromptBuilder(SYSTEM_PROMPTS)

# Med kontext
prompt = builder.get_system_prompt("general", ["Detta är en testchunk."])
print(prompt)

# Utan kontext
prompt = builder.get_system_prompt("general", [])
print(prompt)