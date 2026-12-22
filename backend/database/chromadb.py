import chromadb

chromaClient = chromadb.PersistentClient(path="./chroma_db")

chromaBookCollection = chromaClient.get_or_create_collection(
    name="book_chunks",
    metadata={"hnsw:space": "cosine"}
)