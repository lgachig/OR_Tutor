import os
import glob
import fitz  # PyMuPDF
import chromadb
from app.ai.client import get_embeddings

def chunk_text(text: str, chunk_size: int = 1500, overlap: int = 200) -> list[str]:
    """Divide el texto en fragmentos con solapamiento."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

def build_rag():
    rag_dir = os.path.join(os.path.dirname(__file__), "..", "..", "RAG")
    db_dir = os.path.join(os.path.dirname(__file__), "..", "..", "chroma_db")
    
    print(f"Directorio RAG: {rag_dir}")
    pdf_files = glob.glob(os.path.join(rag_dir, "**", "*.pdf"), recursive=True)
    txt_files = glob.glob(os.path.join(rag_dir, "**", "*.txt"), recursive=True)
    all_files = pdf_files + txt_files
    print(f"Archivos encontrados: {len(all_files)}")

    from chromadb.config import Settings
    chroma_client = chromadb.PersistentClient(
        path=db_dir,
        settings=Settings(anonymized_telemetry=False)
    )
    from app.ai.client import GeminiEmbeddingFunction
    
    # Delete old collection to prevent dimensionality mismatch (384 vs 3072)
    try:
        chroma_client.delete_collection("tutor_knowledge_v2")
    except Exception:
        pass

    collection = chroma_client.create_collection(
        name="tutor_knowledge_v2",
        embedding_function=GeminiEmbeddingFunction()
    )

    docs = []
    metadatas = []
    ids = []
    chunk_counter = 0

    for filepath in all_files:
        filename = os.path.basename(filepath)
        print(f"Procesando: {filename}")
        try:
            if filename.lower().endswith(".pdf"):
                doc = fitz.open(filepath)
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    text = page.get_text()
                    if not text.strip():
                        continue
                    
                    chunks = chunk_text(text)
                    for i, chunk in enumerate(chunks):
                        docs.append(chunk)
                        metadatas.append({"source": filename, "page": page_num + 1, "chunk": i})
                        ids.append(f"{filename}_p{page_num+1}_c{i}")
                        chunk_counter += 1
                doc.close()
            elif filename.lower().endswith(".txt"):
                with open(filepath, "r", encoding="utf-8") as f:
                    text = f.read()
                if text.strip():
                    chunks = chunk_text(text)
                    for i, chunk in enumerate(chunks):
                        docs.append(chunk)
                        metadatas.append({"source": filename, "page": 1, "chunk": i})
                        ids.append(f"{filename}_p1_c{i}")
                        chunk_counter += 1
        except Exception as e:
            print(f"Error leyendo {filename}: {e}")

    print(f"Total de chunks extraídos: {chunk_counter}")
    
    if chunk_counter == 0:
        print("No se extrajo texto. Saliendo.")
        return

    # Insertar en lotes (batch) para no saturar memoria
    import time
    batch_size = 50
    for i in range(0, len(docs), batch_size):
        batch_docs = docs[i : i + batch_size]
        batch_ids = ids[i : i + batch_size]
        batch_metadatas = metadatas[i : i + batch_size]
        
        print(f"Procesando batch {i} a {i + len(batch_docs)}...")
        try:
            collection.upsert(
                documents=batch_docs,
                metadatas=batch_metadatas,
                ids=batch_ids
            )
            time.sleep(3) # Respetar rate limits de Gemini (15 RPM en free tier)

        except Exception as e:
            print(f"Error insertando en Chroma: {e}")

    print("Construcción del RAG completada.")

if __name__ == "__main__":
    build_rag()
