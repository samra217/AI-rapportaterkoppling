
from fastapi.responses import StreamingResponse
import httpx
import json


OLLAMA_BASE_URL = "http://localhost:11434"
"""
class LLM:
    Tar emot ett model namn (str) så att det är lätt att byta.
    System prompts ska vara formaterade som en dict av strings, exv {"general" : du är en...
                                                                    , "grammatical" : ....}

    Den tar också in en FastAPI app för att själv kunna göra API calls.


    Denna klass ska ha hand om att begära svar av Ollama modellen, samt att strömma tillbaka svaret.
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