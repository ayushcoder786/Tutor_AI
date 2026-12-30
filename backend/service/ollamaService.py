import httpx
from core.config import settings

async def generateOllamaResponse(prompt):
    url = f"{settings.ollama_baseurl}/api/chat"
    payload = {"model": settings.ollama_model, 
        "messages": [{"role": "user", "content": prompt}],
        "stream": False }
    result = ""
    async with httpx.AsyncClient(timeout=180.0) as client:
        response = await client.post(url, json=payload)
        result = response.json()
    return {
        "model": result.get("model"),
        "response": result.get("message", {}).get("content", ""),
        "done": result.get("done", False)   }

