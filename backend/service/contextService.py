from .ollamaService import generateOllamaResponse
async def zeroShot(data):
    try:
        prompt = f"""
            Answer the following question without examples
            QUESTION: {data.prompt}
        """

        result = await generateOllamaResponse(prompt)
        return {
            "status": True, "prompt": data.prompt, 
            "result": result
        }
    except Exception as e:
        return {"status": False, "message": str(e)}