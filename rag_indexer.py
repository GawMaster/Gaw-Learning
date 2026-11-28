import os
import shutil
import tempfile
from datetime import datetime, timezone

import chromadb
from dotenv import load_dotenv
from flask import current_app
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings, ChatOllama

from models import db, VectorChunk, Book, ChatSession, ChatMessage, Student

# ----------------------------------------------------------------------
# Services & Environment Connection Setup
# ----------------------------------------------------------------------
# Load .env without overriding environment variables set by Docker Compose
load_dotenv(override=False)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")

embeddings = OllamaEmbeddings(
    model="nomic-embed-text",
    base_url=OLLAMA_BASE_URL
)

# Connect directly to standalone ChromaDB container / local host
CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))

chroma_client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)

vector_store = Chroma(
    client=chroma_client,
    collection_name="library_books",
    embedding_function=embeddings
)

# Optimized ChatOllama instance for fast CPU execution
llm = ChatOllama(
    model=OLLAMA_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=0,
    num_ctx=1024,      # Restricts context window evaluation workload on CPU
    num_predict=256    # Caps output response length to prevent worker timeouts
)


# ----------------------------------------------------------------------
# Indexing & Deletion Helpers
# ----------------------------------------------------------------------

def index_book_to_rag(book: Book, s3_client=None, bucket_name: str = None) -> bool:
    """Reads PDF from S3 or local uploads directory, parses chunks, and indexes into ChromaDB & MySQL."""
    if book.file_type != 'pdf':
        return False

    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{book.file_type}") as tmp:
        tmp_path = tmp.name

    try:
        # Determine file source: S3 download or local uploads folder fallback
        if s3_client and bucket_name:
            s3_client.download_fileobj(bucket_name, book.file_path, tmp)
        else:
            upload_folder = current_app.config.get(
                "UPLOAD_FOLDER", 
                os.path.join(os.path.abspath(os.path.dirname(__file__)), "uploads")
            )
            local_file_path = os.path.join(upload_folder, book.file_path)
            
            if not os.path.exists(local_file_path):
                print(f"[RAG Indexer Error] Local PDF file not found at: {local_file_path}")
                return False
                
            shutil.copyfile(local_file_path, tmp_path)

        loader = PyPDFLoader(tmp_path)
        pages = loader.load()

        for page in pages:
            page.metadata["book_id"] = book.BookID
            page.metadata["book_title"] = book.Title

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        chunks = text_splitter.split_documents(pages)

        # Store in ChromaDB vector store
        try:
            vector_store.add_documents(chunks)
        except Exception as embed_err:
            print(f"[RAG Warning] Vector store embedding skipped (Ollama offline?): {embed_err}")

        # Sync metadata with MySQL Vector_Chunk table
        VectorChunk.query.filter_by(BookID=book.BookID).delete()
        for chunk in chunks:
            vc = VectorChunk(
                BookID=book.BookID,
                Text=chunk.page_content,
                PageNumber=chunk.metadata.get("page", 0)
            )
            db.session.add(vc)

        # Update Book indexed status in MySQL
        book.is_indexed = True
        book.indexed_at = datetime.now(timezone.utc)
        db.session.commit()
        return True

    except Exception as e:
        db.session.rollback()
        print(f"[RAG Indexer Error] Failed to index Book ID {book.BookID}: {e}")
        raise e

    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def delete_book_from_rag(book_id: int):
    """Deletes vectors from ChromaDB and purges chunk records from MySQL."""
    try:
        vector_store.delete(where={"book_id": book_id})
    except Exception as e:
        print(f"[RAG Cleanup Warning] ChromaDB vector removal for Book ID {book_id}: {e}")

    VectorChunk.query.filter_by(BookID=book_id).delete()
    db.session.commit()


# ----------------------------------------------------------------------
# RAG Intent & Chat Engine
# ----------------------------------------------------------------------

def classify_intent(query: str) -> str:
    router_prompt = (
        "Classify the following query into exactly ONE category:\n"
        "- PAGE_LOCATION (asking for specific pages or sections in books)\n"
        "- CATALOG_SEARCH (asking how many books exist, listing categories, or listing books by topic)\n"
        "- RECOMMENDATION (asking for book recommendations for a student/major)\n"
        "- CONTENT_QA (general question about conceptual topics in books)\n\n"
        f"Query: {query}\n\n"
        "Category:"
    )
    try:
        res = llm.invoke(router_prompt).content.strip().upper()
        return res if res in ["PAGE_LOCATION", "CATALOG_SEARCH", "RECOMMENDATION", "CONTENT_QA"] else "CONTENT_QA"
    except Exception:
        return "CONTENT_QA"


def process_rag_chat(student_id: int, session_id: int, user_message: str) -> str:
    # 1. Fetch or create ChatSession in MySQL
    chat_session = ChatSession.query.get(session_id)
    if not chat_session:
        chat_session = ChatSession(SessionID=session_id, StudentID=student_id)
        db.session.add(chat_session)
        db.session.commit()

    # 2. Save user message to MySQL
    user_msg = ChatMessage(SessionID=chat_session.SessionID, Role='user', Content=user_message)
    db.session.add(user_msg)
    db.session.commit()

    # 3. Retrieve Student Profile from MySQL
    student = Student.query.get(student_id)
    student_name = student.StudentName if student else "Student"
    student_role = student.Role if student else "student"

    # 4. Dynamic Vector Search with safety fallback if Chroma/Ollama is offline
    vector_results = []
    try:
        vector_results = vector_store.similarity_search(user_message, k=5)
    except Exception as e:
        print(f"[RAG Chat Warning] Vector search failed (Ollama/Chroma offline?): {e}")

    # 5. Format Vector Excerpts with Metadata (Book Title & Page Number)
    chunk_snippets = []
    for doc in vector_results:
        title = doc.metadata.get("book_title", "Unknown Book")
        page = doc.metadata.get("page", "N/A")
        chunk_snippets.append(f"[Book: '{title}' | Page: {page}]\n{doc.page_content}")
    
    chunks_text = "\n\n---\n\n".join(chunk_snippets) if chunk_snippets else "No specific text excerpts matched."

    # 6. Fetch General Catalog Overview from MySQL
    indexed_books = Book.query.filter_by(is_indexed=True).all()
    total_books_count = Book.query.count()
    
    catalog_list = []
    for b in indexed_books:
        author = f" by {b.Author}" if b.Author else ""
        catalog_list.append(f"• '{b.Title}'{author}")
    
    catalog_summary = "\n".join(catalog_list) if catalog_list else "No books are currently indexed."

    # 7. Single Master Prompt
    master_prompt = f"""You are 'Library AI', the intelligent assistant for the GAW Learning Hub.
You are helping student '{student_name}' (Role: {student_role}).

SYSTEM CATALOG OVERVIEW:
- Total Library Books: {total_books_count}
- Indexed Books Available for AI Search:
{catalog_summary}

RELEVANT BOOK EXCERPTS & PAGES:
{chunks_text}

INSTRUCTIONS FOR GENERATING THE RESPONSE:
1. Answer the user's question directly, accurately, and concisely.
2. If the user asks for recommendations, suggest relevant books from the SYSTEM CATALOG OVERVIEW and explain why.
3. If the user asks where to find information or asks about page numbers, explicitly cite the Book Title and Page Number provided in the RELEVANT BOOK EXCERPTS.
4. If the user asks conceptual or academic questions, answer using the RELEVANT BOOK EXCERPTS.
5. If the user asks general catalog questions (e.g., total books, available subjects), use the SYSTEM CATALOG OVERVIEW.
6. If the context does not contain enough information, state what you know from the catalog and offer guidance.

User Question: {user_message}

Answer:"""

    # 8. Generate LLM Response with fallback if Ollama service is unreachable
    try:
        response = llm.invoke(master_prompt)
        response_text = response.content
    except Exception as llm_err:
        print(f"[RAG Chat Error] LLM invocation failed: {llm_err}")
        response_text = (
            "Library AI is currently offline (Ollama service is unreachable on port 11434). "
            f"However, your database contains {total_books_count} books registered in the catalog."
        )

    # 9. Save assistant response to MySQL
    assistant_msg = ChatMessage(SessionID=chat_session.SessionID, Role='assistant', Content=response_text)
    db.session.add(assistant_msg)
    db.session.commit()

    return response_text