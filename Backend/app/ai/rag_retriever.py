import os
try:
    import chromadb
except ImportError:
    chromadb = None

from app.ai.client import get_embeddings

def retrieve_context(query: str, top_k: int = 4) -> str:
    """
    Convierte la pregunta a vector y busca en ChromaDB los fragmentos más relevantes.
    Devuelve un string formateado con el contexto.
    """
    if chromadb is None:
        return ""

    db_dir = os.path.join(os.path.dirname(__file__), "..", "..", "chroma_db")
    
    if not os.path.exists(db_dir):
        return ""

    try:
        from chromadb.config import Settings
        chroma_client = chromadb.PersistentClient(
            path=db_dir,
            settings=Settings(anonymized_telemetry=False)
        )
        from app.ai.client import GeminiEmbeddingFunction
        collection = chroma_client.get_collection(
            name="tutor_knowledge_v2",
            embedding_function=GeminiEmbeddingFunction()
        )
        
        results = collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        
        if not documents:
            return ""
            
        context_parts = []
        for doc, meta in zip(documents, metadatas):
            source = meta.get("source", "Desconocido")
            page = meta.get("page", "?")
            context_parts.append(f"[Fuente: {source} - Página {page}]\n{doc.strip()}")
            
        return "\n\n".join(context_parts)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error en retrieve_context: {e}")
        return ""
