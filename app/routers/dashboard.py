import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict

from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("", response_model=schemas.DashboardOut)
def get_dashboard_data(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # Fetch all tasks for the current user
    tasks = db.query(models.Task).filter(models.Task.user_id == current_user.user_id).all()
    
    if not tasks:
        return schemas.DashboardOut(
            overall_progress=0.0,
            completed_tasks=0,
            pending_tasks=0,
            streak_counter=0,
            subject_progress=[]
        )

    # 1. Total and completed tasks
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.is_done)
    pending_tasks = total_tasks - completed_tasks
    overall_progress = round((completed_tasks / total_tasks) * 100, 1)

    # 2. Subject-wise breakdown
    subject_map: Dict[str, Dict[str, int]] = {}
    for t in tasks:
        if t.subject not in subject_map:
            subject_map[t.subject] = {"total": 0, "completed": 0}
        subject_map[t.subject]["total"] += 1
        if t.is_done:
            subject_map[t.subject]["completed"] += 1

    subject_progress_list = []
    for sub_name, counts in subject_map.items():
        sub_total = counts["total"]
        sub_completed = counts["completed"]
        sub_progress = round((sub_completed / sub_total) * 100, 1)
        subject_progress_list.append(
            schemas.SubjectProgress(
                subject=sub_name,
                total_tasks=sub_total,
                completed_tasks=sub_completed,
                progress_percentage=sub_progress
            )
        )

    # 3. Streak Counter calculation
    # Group tasks by scheduled date
    tasks_by_date = {}
    for t in tasks:
        d = t.scheduled_date
        if d not in tasks_by_date:
            tasks_by_date[d] = []
        tasks_by_date[d].append(t)

    # Date sets
    scheduled_dates = set(tasks_by_date.keys())
    fully_done_dates = set()
    for d, date_tasks in tasks_by_date.items():
        if all(t.is_done for t in date_tasks):
            fully_done_dates.add(d)

    streak = 0
    today = datetime.date.today()
    
    # Check starting point
    # If today has tasks, and today is fully done, start checking from today
    # If today has tasks, but is not fully done, we look at yesterday to check the active streak
    # If today has no tasks, we check from yesterday
    start_date = today
    if today in scheduled_dates:
        if today not in fully_done_dates:
            # Today's tasks are not fully complete, so the active streak check starts from yesterday
            start_date = today - datetime.timedelta(days=1)
    else:
        # No tasks today, check yesterday
        start_date = today - datetime.timedelta(days=1)

    # Loop backwards from start_date
    current_check = start_date
    min_date = min(scheduled_dates) if scheduled_dates else today

    while current_check >= min_date:
        if current_check in scheduled_dates:
            if current_check in fully_done_dates:
                streak += 1
            else:
                # Had tasks but they were not completed, streak is broken
                break
        # If no tasks scheduled on current_check, skip it (doesn't break the streak)
        current_check -= datetime.timedelta(days=1)

    return schemas.DashboardOut(
        overall_progress=overall_progress,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        streak_counter=streak,
        subject_progress=subject_progress_list
    )
