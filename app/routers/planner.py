import json
import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from .. import models, schemas, auth
from ..services.ai_service import AIService

router = APIRouter(prefix="/api/planner", tags=["Study Planner"])

@router.post("/generate", response_model=schemas.StudyPlanOut)
def generate_plan(plan_in: schemas.StudyPlanCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    # 1. Clean up existing study plans and tasks for this user (only 1 active plan at a time)
    old_plans = db.query(models.StudyPlan).filter(models.StudyPlan.user_id == current_user.user_id).all()
    for op in old_plans:
        db.delete(op)
    db.commit()

    # Convert Pydantic subject objects to dicts for AI service
    subjects_list = [{"name": s.name, "difficulty": s.difficulty, "syllabus": s.syllabus} for s in plan_in.subjects]
    
    # 2. Call AI service to generate study plan
    ai_generated_plan = AIService.generate_study_plan(
        exam_date=plan_in.exam_date,
        daily_hours=plan_in.daily_hours,
        subjects=subjects_list
    )
    
    # 3. Create StudyPlan database record
    db_plan = models.StudyPlan(
        user_id=current_user.user_id,
        exam_date=plan_in.exam_date,
        daily_hours=plan_in.daily_hours,
        subjects=json.dumps(subjects_list),
        plan_data=json.dumps(ai_generated_plan)
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    
    # 4. Insert tasks generated in the plan schedule
    try:
        schedule = ai_generated_plan.get("schedule", [])
        for day in schedule:
            date_str = day.get("date")
            try:
                task_date = datetime.date.fromisoformat(date_str)
            except Exception:
                task_date = datetime.date.today() + datetime.timedelta(days=int(day.get("day_number", 1)))
                
            for task in day.get("tasks", []):
                db_task = models.Task(
                    plan_id=db_plan.plan_id,
                    user_id=current_user.user_id,
                    subject=task.get("subject", "General Study"),
                    topic=task.get("topic", "Self Study"),
                    study_guide=task.get("study_guide", ""),
                    scheduled_date=task_date,
                    is_done=False
                )
                db.add(db_task)
        db.commit()
    except Exception as e:
        print(f"Error creating tasks from plan: {e}")
        # Rollback tasks if anything fails, but keep the plan
        db.rollback()

    # Re-fetch plan to ensure all relationships are updated
    db_plan = db.query(models.StudyPlan).filter(models.StudyPlan.plan_id == db_plan.plan_id).first()
    
    # Construct response matching StudyPlanOut schema
    return schemas.StudyPlanOut(
        plan_id=db_plan.plan_id,
        user_id=db_plan.user_id,
        exam_date=db_plan.exam_date,
        daily_hours=db_plan.daily_hours,
        subjects=json.loads(db_plan.subjects),
        plan_data=json.loads(db_plan.plan_data),
        created_at=db_plan.created_at
    )

@router.get("/plan", response_model=schemas.StudyPlanOut)
def get_plan(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_plan = db.query(models.StudyPlan).filter(models.StudyPlan.user_id == current_user.user_id).order_by(models.StudyPlan.created_at.desc()).first()
    if not db_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No study plan found. Please generate one."
        )
        
    return schemas.StudyPlanOut(
        plan_id=db_plan.plan_id,
        user_id=db_plan.user_id,
        exam_date=db_plan.exam_date,
        daily_hours=db_plan.daily_hours,
        subjects=json.loads(db_plan.subjects),
        plan_data=json.loads(db_plan.plan_data),
        created_at=db_plan.created_at
    )
