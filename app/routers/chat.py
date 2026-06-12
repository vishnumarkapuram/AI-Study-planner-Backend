from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from .. import models, schemas, auth
from ..services.ai_service import AIService

router = APIRouter(prefix="/api/chat", tags=["Chat Doubt Solver"])

@router.post("", response_model=schemas.ChatOut)
def ask_doubt(
    chat_in: schemas.ChatCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # 1. Save user's chat message to DB
    user_chat = models.ChatHistory(
        user_id=current_user.user_id,
        role="user",
        message=chat_in.message
    )
    db.add(user_chat)
    db.commit()
    db.refresh(user_chat)

    # 2. Get previous chat history (limit to last 10 messages for context window)
    history_records = db.query(models.ChatHistory).filter(
        models.ChatHistory.user_id == current_user.user_id
    ).order_by(models.ChatHistory.created_at.desc()).offset(1).limit(10).all()
    
    # Format history records for the AI service (chronological order)
    formatted_history = []
    for record in reversed(history_records):
        formatted_history.append({
            "role": record.role,
            "message": record.message
        })

    # 3. Call AI Service to solve doubt
    ai_response_text = AIService.solve_doubt(
        doubt_message=chat_in.message,
        chat_history=formatted_history
    )

    # 4. Save AI's response message to DB
    ai_chat = models.ChatHistory(
        user_id=current_user.user_id,
        role="ai",
        message=ai_response_text
    )
    db.add(ai_chat)
    db.commit()
    db.refresh(ai_chat)

    return ai_chat

@router.get("/history", response_model=List[schemas.ChatOut])
def get_chat_history(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return db.query(models.ChatHistory).filter(
        models.ChatHistory.user_id == current_user.user_id
    ).order_by(models.ChatHistory.created_at.asc()).all()
