from .ollamaService import generateOllamaResponse

def constructPrompt(data):
    systemPrompt = data.systemPrompt or (
        "You are a helpful AI tutor"
        "Provide accurate, clear and educational responses"
    )

    userPrompt = f"""USER INSTRUCTIONS:{data.prompt}"""
    if data.context:
        userPrompt += f"""CONTEXT:{data.context} """

    userPrompt += f"""
        OUTPUT SPECIFICATION:
        Return only valid JSON object.
        Do not include Markdown code fences or any text outside the JSON

        Required JSON structure:
        {
            {"response": "Your generated response"}
        }
    """

    return {
        "systemPrompt": systemPrompt,
        "userPrompt": userPrompt
    }

async def analyzePromptEngineering(data):
    try:
        constructedPrompt = constructPrompt(data)

        completePrompt = f"""
            SYSTEM PROMPT:
            {constructedPrompt["systemPrompt"]}

            USER PROMPT:
            {constructedPrompt["userPrompt"]}
        """

        #Version 1: Original user prompt
        originalResult = await generateOllamaResponse(data.prompt)

        #Version 2: Structured prompt
        structuredResult = await generateOllamaResponse(completePrompt)

        return {
            "status": True,
            "originalPrompt": data.prompt,
            "originalResult": originalResult,
            "structuredPrompt": completePrompt,
            "structuredResult": structuredResult
        }
    except Exception as e:
        return {"status": False, "message": str(e)}

