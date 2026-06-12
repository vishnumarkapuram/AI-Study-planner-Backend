# AI-Based Study Planner & Doubt Solver - Backend

This is the backend server for the **AI-Based Study Planner & Doubt Solver**, handling the API services, authentication, AI-based revision scheduling, doubt solver, and PDF RAG parsing.

## Tech Stack
* **Framework:** FastAPI (Python)
* **Database & ORM:** SQLite with SQLAlchemy (ORM) and Pydantic (validation)
* **AI APIs:** Google Gemini API / OpenAI API integration
* **RAG (Retrieval-Augmented Generation):** PyMuPDF (text extraction), Custom Cosine Similarity Vector Search with TF-IDF fallback search.

## Getting Started

### Prerequisites
* Python 3.9+ installed.

### Setup and Running

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment:
   * **Windows:**
     ```bash
     py -m venv venv
     ```
   * **macOS/Linux:**
     ```bash
     python3 -m venv venv
     ```

3. Activate the virtual environment:
   * **Windows (Command Prompt):**
     ```cmd
     venv\Scripts\activate.bat
     ```
   * **Windows (PowerShell):**
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   * **macOS / Linux:**
     ```bash
     source venv/bin/activate
     ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

5. Configure environment variables in `.env`:
   ```env
   DATABASE_URL=sqlite:///./study_planner.db
   JWT_SECRET=supersecretjwtkeyforstudyplanner12345!
   GEMINI_API_KEY=your_google_gemini_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```
   *Note: If no API key is specified, the application falls back to local offline mock planners and TF-IDF search.*

6. Start the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

7. Interactive Swagger API Docs will be available at: http://localhost:8000/docs
