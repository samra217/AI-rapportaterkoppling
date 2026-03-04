
from fastapi.responses import StreamingResponse
import httpx
import json


OLLAMA_BASE_URL = "http://localhost:11434"


"""
LLM hanterar kommunikation med Ollama API för att generera och strömma
LLM-svar till frontend via Server-Sent Events (SSE).

:param model_name: Namn på modellen som ska användas.
:param system_prompts: Dict[str, str] där nyckeln representerar
                       typ av återkoppling (exv "general", "grammatical")
                       och värdet är motsvarande system-prompt.

Klassen:
- Bygger systemprompt med RAG-kontext (RAG ej ännu implementerat)
- Skapar payload till Ollama
- Strömmar tokens asynkront tillbaka till frontend
"""
class LLM:
    def __init__(self, model_name : str, system_prompts : dict[str, str]):
        self.model_name = model_name
        self.system_prompts = system_prompts



    async def stream_response(self,text : str, context : list[str],feedback_type : str):
        base_system_prompt = self.system_prompts.get(feedback_type, "")
        rag_context = "\n\n".join(context)

        system_prompt = self.create_system_prompt(base_system_prompt, rag_context)
        payload = self.create_payload(system_prompt, text)

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{OLLAMA_BASE_URL}/api/chat",
                json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            
                            # Ollama skickar varje token i "message.content"
                            if "message" in data:
                                content = data["message"].get("content", "")
                                if content:
                                    # Skicka som Server-Sent Event
                                    yield f"data: {json.dumps({'token': content})}\n\n"
                            
                            # Kolla om det är sista meddelandet
                            if data.get("done", False):
                                yield f"data: {json.dumps({'done': True})}\n\n"
                                break
                        except json.JSONDecodeError:
                            continue

                            
        

        ###HELPERS###
    def create_system_prompt(self,base_system_prompt : str,  context : str) ->str:
        return f""" 
        {base_system_prompt}

        Använd följande som kontext när du besvarar frågan. 
        Om svaret inte finns i kontexten så ska du inte gissa.

        Kontext:
        {context}
        """
        
    def create_payload(self, system_prompt: str, text: str) -> dict:
        return {
        "model" : self.model_name,
        "messages" : [
            {"role" : "system", "content" : system_prompt},
            {"role" : "user", "content" : text}
        ],
        "stream": True
        }