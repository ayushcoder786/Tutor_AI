# from google import genai
# from core.config import settings
# client=genai.Client(api_key=settings.gemini_apikey)
# from datetime import datetime, timezone

# async def generateResponse(data,payload,db):
#     try:
#         prompt = f'''
#         Your answer will be given in the mentioned language: {data.language}      
#         Question: {data.query}  
#         '''        
#         response=await client.aio.models.generate_content(model=settings.gemini_model,contents=prompt)
        
        
#         usage = response.usage_metadata
#         inputTokens = usage.prompt_token_count
#         outputTokens = usage.candidates_token_count
#         totalTokens = usage.total_token_count
#         tokenEconomics = await calculateTokenEconomics(inputTokens, outputTokens, totalTokens);
#         analyzeToken = await analyzeTokenization(data)
#         economicsData={
#             "userid": payload["userid"],
#             "model": settings.gemini_model,
#             "query": data.query,
#             "language": data.language,
#             "tokeneconomics": tokenEconomics,
#             "analyzeToken": analyzeToken,
#             "createdat": datetime.now(timezone.utc)
#         }
#         tokeneconomics_collection = db["tokeneconomics"]

#         #Delete existing history from DB
#         await tokeneconomics_collection.delete_one(
#             {"userid": payload["userid"]})

#         #Insert into DB
#         await tokeneconomics_collection.insert_one(economicsData)    
        
#         return {"status": True, "response": response.text} 
#     except Exception as e:
#         return {"status": False, "message": str(e)}

# async def generateStreamResponse(data):
#     try:
#         prompt = f"""
#         Your answer will be given in the mentioned Language: {data.language}
#         Question: {data.query}
#         """

#         async for chunk in await client.aio.models.generate_content_stream(
#             model=settings.gemini_model,
#             contents=prompt
#         ):
#             if chunk.text:
#                 yield chunk.text

#     except Exception as e:
#         yield f"\n[Error]: {str(e)}"


# from google.genai import types
# async def generateResponseImage(data,image=None):
#     try:
#         prompt = f"""
#         Your answer will be given in the mentioned Language: {data.language}
#         Question: {data.query}
#         """

#         content = [prompt]
#         if image:
#             image_bytes = await image.read()
#             content.append(types.Part.from_bytes(
#                 data=image_bytes, mime_type=image.content_type
#             ))        

#         response=await client.aio.models.generate_content(
#             model=settings.gemini_model,
#             contents=content
#         )
#         return {
#             "status": True, 
#             "response": response.text
#         } 
#     except Exception as e:
#         return {
#             "status": False, 
#             "message": str(e)
#         }

# async def generateVideoResponse(data):
#     try:
#         prompt = f"""
#         Your answer will be given in the mentioned Language: {data.language}
#         Question: {data.query}
#         """

#         content = [prompt]
#         if data.youtube_url:
#             content.append(types.Part.from_url(
#                 url=data.youtube_url
#             ))        

#         response=await client.aio.models.generate_content(
#             model=settings.gemini_model,
#             contents=content
#         )
#         return {
#             "status": True, 
#             "response": response.text
#         } 
#     except Exception as e:
#         return {
#             "status": False, 
#             "message": str(e)
#         }

# import asyncio
# from transformers import AutoTokenizer
# from functools import lru_cache

# @lru_cache(maxsize=1)
# def get_tokenizer(modelName):
#     return AutoTokenizer.from_pretrained(modelName)

# def tokenizeText(text, modelName):
#     tokenizer = get_tokenizer(modelName)
#     # tokenizer = loadTokenizer(modelName)
#     encoded = tokenizer(text, add_special_tokens=False)
#     tokens = tokenizer.convert_ids_to_tokens(encoded["input_ids"])
#     return {
#         "tokenizer": modelName,
#         "tokens": tokens,
#         "token_ids": encoded["input_ids"],
#         "token_count": len(encoded["input_ids"])
#     }

# async def analyzeTokenization(data):
#     try:
#         tokenizers = {
#             "BPE": "gpt2",
#             "WordPiece": "bert-base-multilingual-cased",
#             "SentencePiece": "google/mt5-small"
#         }
#         results = {}
#         for algorithm, modelName in tokenizers.items():
#             results[algorithm] = await asyncio.to_thread(tokenizeText, data.query, modelName)
#         return{
#             "status": True,
#             "language": data.language,
#             "query_text": data.query,
#             "results": results
#         }  
#     except Exception as e:
#         return {"status": False, "message": str(e)}

# async def calculateTokenEconomics(inputToken, outputToken, totalToken):
#     inputCost = (inputToken * settings.input_price_per_million) / 1000000
#     outputCost = (outputToken * settings.output_price_per_million) / 1000000
#     totalCost = inputCost + outputCost

#     contextWindow = settings.context_window
#     contextUtilization = ((totalToken / contextWindow) * 100 if contextWindow>0 else None)

#     return {
#         "usage":{
#             "input_tokens": inputToken,
#             "output_tokens": outputToken,
#             "total_tokens": totalToken
#         },
#         "cost":{
#             "input_cost": round(inputCost, 8),
#             "output_cost": round(outputCost, 8),
#             "total_cost": round(totalCost, 8),
#             "currency": "USD",
#             "pricing_configured": (settings.input_price_per_million>0 and settings.output_price_per_million>0)
#         },
#         "context":{
#             "context_window": contextWindow,
#             "utilization_percentage": round(contextUtilization, 2) 
#         }
#     }

# async def analyzeTokenEconomics(db,payload):
#     try:
#         tokeneconomics_collection = db["tokeneconomics"]

#         result = await tokeneconomics_collection.find_one(
#             {"userid": payload["userid"]}
#         )

#         if result and "_id" in result:
#             result["_id"] = str(result["_id"])

#         return {"status": True, "data": result}

#     except Exception as e:
#         return {"status": False, "message": str(e)}



import asyncio
from datetime import datetime, timezone
from functools import lru_cache

from google import genai
from google.genai import types
from transformers import AutoTokenizer

from core.config import settings


client = genai.Client(api_key=settings.gemini_apikey)


# 1. Generate Gemini Response
async def generateResponse(data, payload, db):
    try:
        prompt = f"""
        Your answer will be given in the mentioned language: {data.language}
        Question: {data.query}
        """

        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=prompt
        )

        usage = response.usage_metadata

        inputTokens = usage.prompt_token_count or 0
        outputTokens = usage.candidates_token_count or 0
        totalTokens = usage.total_token_count or 0

        tokenEconomics = await calculateTokenEconomics(
            inputTokens,
            outputTokens,
            totalTokens
        )

        analyzeToken = await analyzeTokenization(data)

        economicsData = {
            "userid": payload["userid"],
            "model": settings.gemini_model,
            "query": data.query,
            "language": data.language,
            "tokeneconomics": tokenEconomics,
            "analyzeToken": analyzeToken,
            "createdat": datetime.now(timezone.utc)
        }

        tokeneconomics_collection = db["tokeneconomics"]

        # Keep only the latest record per user
        await tokeneconomics_collection.delete_one(
            {"userid": payload["userid"]}
        )

        await tokeneconomics_collection.insert_one(economicsData)

        return {
            "status": True,
            "response": response.text
        }

    except Exception as e:
        return {
            "status": False,
            "message": str(e)
        }


# 2. Generate Streaming Response
async def generateStreamResponse(data):
    try:
        prompt = f"""
        Your answer will be given in the mentioned language: {data.language}
        Question: {data.query}
        """

        async for chunk in await client.aio.models.generate_content_stream(
            model=settings.gemini_model,
            contents=prompt
        ):
            if chunk.text:
                yield chunk.text

    except Exception as e:
        yield f"\n[Error]: {str(e)}"


# 3. Generate Image Response
async def generateResponseImage(data, image=None):
    try:
        prompt = f"""
        Your answer will be given in the mentioned language: {data.language}
        Question: {data.query}
        """

        content = [prompt]

        if image:
            image_bytes = await image.read()

            content.append(
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type=image.content_type or "application/octet-stream"
                )
            )

        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=content
        )

        return {
            "status": True,
            "response": response.text
        }

    except Exception as e:
        return {
            "status": False,
            "message": str(e)
        }


# 4. Generate Video Response
async def generateVideoResponse(data):
    try:
        prompt = f"""
        Your answer will be given in the mentioned language: {data.language}
        Question: {data.query}
        """

        content = [prompt]

        if data.youtube_url:
            content.append(
                types.Part.from_uri(
                    file_uri=str(data.youtube_url),
                    mime_type="video/mp4"
                )
            )

        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=content
        )

        return {
            "status": True,
            "response": response.text
        }

    except Exception as e:
        return {
            "status": False,
            "message": str(e)
        }


# 5. Tokenizer Initialization
@lru_cache(maxsize=3)
def get_tokenizer(modelName):
    return AutoTokenizer.from_pretrained(
        modelName,
        use_fast=False
    )


# 6. Tokenize Text
def tokenizeText(text, modelName):
    tokenizer = get_tokenizer(modelName)

    encoded = tokenizer(
        text,
        add_special_tokens=False
    )

    tokens = tokenizer.convert_ids_to_tokens(
        encoded["input_ids"]
    )

    return {
        "tokenizer": modelName,
        "tokens": tokens,
        "token_ids": encoded["input_ids"],
        "token_count": len(encoded["input_ids"])
    }


# 7. Analyze Tokenization
async def analyzeTokenization(data):
    tokenizers = {
        "BPE": "gpt2",
        "WordPiece": "bert-base-multilingual-cased",
        "SentencePiece": "google/mt5-small"
    }

    results = {}

    for algorithm, modelName in tokenizers.items():
        try:
            results[algorithm] = await asyncio.to_thread(
                tokenizeText,
                data.query,
                modelName
            )

        except Exception as e:
            results[algorithm] = {
                "status": False,
                "message": str(e)
            }

    return {
        "status": True,
        "language": data.language,
        "query_text": data.query,
        "results": results
    }


# 8. Calculate Token Economics
async def calculateTokenEconomics(inputToken, outputToken, totalToken):
    inputCost = (
        inputToken * settings.input_price_per_million
    ) / 1000000

    outputCost = (
        outputToken * settings.output_price_per_million
    ) / 1000000

    totalCost = inputCost + outputCost

    contextWindow = settings.context_window

    contextUtilization = (
        round((totalToken / contextWindow) * 100, 2)
        if contextWindow > 0 else None
    )

    return {
        "usage": {
            "input_tokens": inputToken,
            "output_tokens": outputToken,
            "total_tokens": totalToken
        },
        "cost": {
            "input_cost": round(inputCost, 8),
            "output_cost": round(outputCost, 8),
            "total_cost": round(totalCost, 8),
            "currency": "USD",
            "pricing_configured": (
                settings.input_price_per_million > 0
                and settings.output_price_per_million > 0
            )
        },
        "context": {
            "context_window": contextWindow,
            "utilization_percentage": contextUtilization
        }
    }


# 9. Retrieve Token Economics
async def analyzeTokenEconomics(db, payload):
    try:
        tokeneconomics_collection = db["tokeneconomics"]

        result = await tokeneconomics_collection.find_one(
            {"userid": payload["userid"]}
        )

        if result and "_id" in result:
            result["_id"] = str(result["_id"])

        return {
            "status": True,
            "data": result
        }

    except Exception as e:
        return {
            "status": False,
            "message": str(e)
        }
