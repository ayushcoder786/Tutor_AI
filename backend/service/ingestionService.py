import re
from functools import lru_cache
from sentence_transformers import SentenceTransformer

from database.chromadb import chromaBookCollection

@lru_cache(maxsize=1)
def loadEmbeddingModel():
    model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu"
    )
    return model

async def loadforIngestion(data, db):
    try:
        #Validate chunk configuration
        if data.chunkOverlap > data.chunkSize :
            raise Exception("Chunk overlap must be smaller than chunk size")

        #Stage 1: Loading
        books_collection = db["books"]
        books = await books_collection.find().to_list(length=None)

        #Stage 2: Cleaning
        chunks = []
        validBooks = 0
        for book in books:
            description = book["description"]

            #Clean the text
            description = re.sub(r"\s+", " ", description).strip()

            #Skip the iteration if no description
            if not description:
                continue

            validBooks += 1

            #Stage 3-4: Prepare metadata and generate chunk with overlap
            start = 0
            chunkIndex = 0

            #Split text into words
            words = description.split()

            #Generate chunk with overlap
            while start < len(words):
                end = start + data.chunkSize

                #Prepare chunk text
                chunkText = " ".join(words[start : end])

                #Prepare metadata and add into chunk
                chunks.append({
                    "_id": str(book["_id"]),
                    "title": book["title"],
                    "chunkIndex": chunkIndex,
                    "chunkText": chunkText
                })

                chunkIndex += 1
                #Move forward with overlap
                start += data.chunkSize - data.chunkOverlap
        #Return the response
        return {
            "status": True,
            "totalBook": len(books),
            "validBook": validBooks,
            "chunkSize": data.chunkSize,
            "chunkOverlap": data.chunkOverlap,
            "chunks": chunks
        }
    except Exception as e:
        return {"status": False, "message": str(e)}

async def storeChunksInChroma(data, db):
    try:
        #Step 1: Load book chunks
        ingestionResult = await loadforIngestion(data, db)
        if not ingestionResult["status"]:
            raise Exception(ingestionResult["message"])
        chunks = ingestionResult.get("chunks", [])
        if not chunks:
            raise Exception("No chunks are available to store")

        #Step 2: Prepare a document
        documents = [chunk["chunkText"] for chunk in chunks]

        #Step 3: Generate vector embeddings
        model = loadEmbeddingModel()
        embeddings = model.encode(documents)

        #Step 4: Prepare metadatas
        ids = []
        metadatas = []
        for chunk in chunks:
            chunkId = f"{chunk["_id"]}_{chunk["chunkIndex"]}"
            
            ids.append(chunkId)
            
            metadatas.append({
                "chunkId": chunkId,
                "title": chunk["title"]
            })

        #Step 5: Store vector embedding, documents and metadatas in ChromaDB
        chromaBookCollection.upsert(
            ids=ids,
            embeddings=embeddings.tolist(),
            documents=documents,
            metadatas=metadatas
        )

        return {
            "status": True,
            "message": "Chunks successfulls stored in ChromaBD",
            "totalBook": ingestionResult["totalBook"],
            "validBook": ingestionResult["validBook"],
            "totalChunks": len(chunks)
        }
    
    except Exception as e:
        return {"status": False, "message": str(e)}

async def searchinChroma(data):
    try:
        # Step 1: Generate vector embedding for the query
        model = loadEmbeddingModel()
        queryEmbedding = model.encode(data.query)
        # Step 2: Search in ChromaDB
        searchResult = chromaBookCollection.query(
            query_embeddings=[queryEmbedding.tolist()],
            n_results=data.topk,
            include=["metadatas", "documents", "distances"]
        )
        # Step 3: Prepare the response
        results = []
        for index in range(len(searchResult["ids"][0])):
            distance = searchResult["distances"][0][index]
            results.append({
                "chunkId": searchResult["ids"][0][index],
                "metadata": searchResult["metadatas"][0][index],
                "chunkText": searchResult["documents"][0][index],
                "distance": round(distance, 2)
            })
        # Step 4: Return the response
        return {
            "status": True,
            "query": data.query,
            "results": results
        }
    except Exception as e:
        return {
            "status": False,
            "message": str(e)
        }

