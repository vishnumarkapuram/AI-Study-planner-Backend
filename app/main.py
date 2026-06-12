from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import auth, planner, tasks, chat, pdf, dashboard, user

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI-Based Study Planner & Doubt Solver API",
    description="Backend API for AI-based Study Planner & Doubt Solver, supporting study plan generation, doubt solver chat, and PDF RAG.",
    version="1.0.0"
)

# CORS configurations
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to AI-Based Study Planner & Doubt Solver API. Visit /docs for documentation."}

# Include routers
app.include_router(auth.router)
app.include_router(planner.router)
app.include_router(tasks.router)
app.include_router(chat.router)
app.include_router(pdf.router)
app.include_router(dashboard.router)
app.include_router(user.router)
