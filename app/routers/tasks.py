import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])

@router.get("", response_model=List[schemas.TaskOut])
def get_tasks(
    view: Optional[str] = "all", # 'today', 'week', 'all'
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    query = db.query(models.Task).filter(models.Task.user_id == current_user.user_id)
    today = datetime.date.today()
    
    if view == "today":
        query = query.filter(models.Task.scheduled_date == today)
    elif view == "week":
        # Get tasks for the next 7 days starting today
        end_of_week = today + datetime.timedelta(days=6)
        query = query.filter(models.Task.scheduled_date >= today, models.Task.scheduled_date <= end_of_week)
        
    return query.order_by(models.Task.scheduled_date.asc(), models.Task.task_id.asc()).all()

@router.put("/{task_id}/complete", response_model=schemas.TaskOut)
def complete_task(
    task_id: int,
    toggle: schemas.TaskCompleteToggle,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    db_task = db.query(models.Task).filter(
        models.Task.task_id == task_id,
        models.Task.user_id == current_user.user_id
    ).first()
    
    if not db_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
        
    db_task.is_done = toggle.is_done
    db.commit()
    db.refresh(db_task)
    return db_task
