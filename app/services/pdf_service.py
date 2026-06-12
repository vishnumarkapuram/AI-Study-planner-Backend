import os
import re
import math
from typing import List, Dict, Any, Tuple
import fitz  # PyMuPDF
import google.generativeai as genai
import openai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

class PDFService:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """
        Extracts all text from a PDF file using PyMuPDF.
        """
        doc = fitz.open(file_path)
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        doc.close()
        return text

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> List[str]:
        """
        Splits text into chunks with overlap.
        """
        # Clean text
        text = re.sub(r'\s+', ' ', text).strip()
        if not text:
            return []
            
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = min(start + chunk_size, text_len)
            
            # Try to align chunk end with a space or punctuation
            if end < text_len:
                # Search backwards for a space in the last 50 characters
                space_idx = text.rfind(' ', end - 50, end)
                if space_idx != -1:
                    end = space_idx
            
            chunks.append(text[start:end].strip())
            start = end - overlap
            if start >= text_len - overlap:
                break
                
        return chunks

    @classmethod
    def _get_embedding_gemini(cls, text: str) -> List[float]:
        """
        Fetches text embedding using Google Gemini API.
        """
        if not GEMINI_API_KEY:
            return []
        try:
            result = genai.embed_content(
                model="models/text-embedding-004",
                content=text,
                task_type="retrieval_document"
            )
            return result["embedding"]
        except Exception as e:
            print(f"Gemini embedding error: {e}")
            return []

    @classmethod
    def _get_embedding_openai(cls, text: str) -> List[float]:
        """
        Fetches text embedding using OpenAI API.
        """
        if not OPENAI_API_KEY:
            return []
        try:
            openai.api_key = OPENAI_API_KEY
            response = openai.embeddings.create(
                model="text-embedding-3-small",
                input=[text]
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"OpenAI embedding error: {e}")
            return []

    @classmethod
    def _cosine_similarity(cls, vec1: List[float], vec2: List[float]) -> float:
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot_product / (norm1 * norm2)

    @classmethod
    def _search_vector_rag(cls, query: str, chunks: List[str]) -> List[Tuple[str, float]]:
        """
        RAG search using API embeddings.
        """
        query_vec = []
        if GEMINI_API_KEY:
            query_vec = cls._get_embedding_gemini(query)
            if query_vec:
                chunk_vecs = [cls._get_embedding_gemini(c) for c in chunks]
                scores = [cls._cosine_similarity(query_vec, cv) for cv in chunk_vecs]
                return sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)
        elif OPENAI_API_KEY:
            # We construct query embedding
            try:
                openai.api_key = OPENAI_API_KEY
                response = openai.embeddings.create(model="text-embedding-3-small", input=query)
                query_vec = response.data[0].embedding
                # For multiple chunks, get embeddings in batch to save time
                response_chunks = openai.embeddings.create(model="text-embedding-3-small", input=chunks[:30]) # Limit chunks to speed up
                chunk_vecs = [item.embedding for item in response_chunks.data]
                scores = [cls._cosine_similarity(query_vec, cv) for cv in chunk_vecs]
                return sorted(zip(chunks[:30], scores), key=lambda x: x[1], reverse=True)
            except Exception as e:
                print(f"OpenAI batch embedding error: {e}")
                
        return []

    @classmethod
    def _search_tfidf_rag(cls, query: str, chunks: List[str]) -> List[Tuple[str, float]]:
        """
        Fallback TF-IDF style keyword search in pure Python.
        """
        def tokenize(text: str) -> List[str]:
            return re.findall(r'\w+', text.lower())

        query_tokens = set(tokenize(query))
        if not query_tokens:
            return [(c, 0.0) for c in chunks]

        # Calculate inverse document frequency (IDF) for query tokens
        doc_count = len(chunks)
        idf = {}
        for token in query_tokens:
            # Count chunks containing token
            containing_docs = sum(1 for c in chunks if token in tokenize(c))
            # Smooth IDF
            idf[token] = math.log((1 + doc_count) / (1 + containing_docs)) + 1.0

        scores = []
        for chunk in chunks:
            chunk_tokens = tokenize(chunk)
            if not chunk_tokens:
                scores.append((chunk, 0.0))
                continue
                
            # Calculate Term Frequency (TF)
            score = 0.0
            for token in query_tokens:
                tf = chunk_tokens.count(token) / len(chunk_tokens)
                score += tf * idf[token]
            scores.append((chunk, score))

        return sorted(scores, key=lambda x: x[1], reverse=True)

    @classmethod
    def query_pdf(cls, query: str, pdf_text: str) -> Dict[str, Any]:
        """
        Queries a PDF text using RAG (with Vector or TF-IDF search) and returns an AI-generated answer.
        """
        chunks = cls.chunk_text(pdf_text)
        if not chunks:
            return {"answer": "The uploaded document appears to be empty or unscannable.", "source_reference": None}

        # Retrieve relevant chunks
        ranked_chunks = []
        if GEMINI_API_KEY or OPENAI_API_KEY:
            ranked_chunks = cls._search_vector_rag(query, chunks)
            
        # Fallback to TF-IDF if API keys are absent or failed
        if not ranked_chunks:
            ranked_chunks = cls._search_tfidf_rag(query, chunks)

        # Select top 3 relevant chunks
        top_chunks = [c[0] for c in ranked_chunks[:3]]
        context = "\n---\n".join(top_chunks)
        
        # Build prompt for answering
        prompt = f"""
        You are an academic AI Assistant. Answer the user's question using ONLY the provided text excerpt from an uploaded PDF.
        If the answer cannot be found in the excerpt, reply stating that the information is not present in the document.
        Keep your answer structured, clear, and academic.

        EXCERPT FROM DOCUMENT:
        {context}

        QUESTION:
        {query}
        """

        # Generate answer using LLM
        answer = ""
        client_type = "mock"
        if GEMINI_API_KEY:
            try:
                model = genai.GenerativeModel('gemini-2.5-flash')
                response = model.generate_content(prompt)
                answer = response.text
                client_type = "gemini"
            except Exception:
                pass
        elif OPENAI_API_KEY:
            try:
                openai.api_key = OPENAI_API_KEY
                response = openai.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}]
                )
                answer = response.choices[0].message.content
                client_type = "openai"
            except Exception:
                pass

        if not answer:
            # Local fallback summary response
            answer = f"Based on the local match from your PDF notes:\n\n"
            for i, chunk in enumerate(top_chunks, 1):
                answer += f"**Matching Section {i}:**\n> ...{chunk[:300]}...\n\n"
            answer += "*(Configure your Gemini API key in the backend `.env` file to generate complete AI-synthesized responses)*"

        # Return answer and source reference
        source_ref = top_chunks[0] if top_chunks else None
        return {
            "answer": answer,
            "source_reference": source_ref
        }

    @classmethod
    def generate_summary(cls, pdf_text: str) -> str:
        """
        Generates a summary of the PDF.
        """
        # Take the first ~8000 characters to summarize to avoid token overflow
        sample_text = pdf_text[:8000]
        
        prompt = f"""
        Provide a concise, professional executive summary of the following textbook/course notes.
        Highlight the main topics discussed, core formulas/theorems, and key takeaways.
        Format your response beautifully with bullet points and bold headers.

        TEXT:
        {sample_text}
        """

        answer = ""
        if GEMINI_API_KEY:
            try:
                model = genai.GenerativeModel('gemini-2.5-flash')
                response = model.generate_content(prompt)
                answer = response.text
            except Exception:
                pass
        elif OPENAI_API_KEY:
            try:
                openai.api_key = OPENAI_API_KEY
                response = openai.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}]
                )
                answer = response.choices[0].message.content
            except Exception:
                pass

        if not answer:
            # Fallback
            word_count = len(pdf_text.split())
            char_count = len(pdf_text)
            answer = f"### Document Summary (Offline Mode)\n\n"
            answer += f"* **File Size Info:** Approximately {word_count} words and {char_count} characters.\n"
            answer += f"* **First Paragraph Excerpt:** {pdf_text[:400]}...\n\n"
            answer += "*(Please set a valid API key in `.env` to enable full AI summaries)*"
            
        return answer
