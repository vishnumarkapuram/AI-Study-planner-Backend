from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/api/user", tags=["User Profile"])

@router.get("/profile", response_model=schemas.ProfileOut)
def get_profile(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    total_plans = db.query(models.StudyPlan).filter(models.StudyPlan.user_id == current_user.user_id).count()
    total_pdfs = db.query(models.PDFDocument).filter(models.PDFDocument.user_id == current_user.user_id).count()
    
    return schemas.ProfileOut(
        user_id=current_user.user_id,
        username=current_user.username,
        email=current_user.email,
        created_at=current_user.created_at,
        total_plans=total_plans,
        total_pdfs=total_pdfs
    )

@router.put("/profile", response_model=schemas.ProfileOut)
def update_profile(
    profile_update: schemas.ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # Check if username is being changed and is already taken
    if profile_update.username and profile_update.username != current_user.username:
        existing_username = db.query(models.User).filter(models.User.username == profile_update.username).first()
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken"
            )
        current_user.username = profile_update.username

    # Check if email is being changed and is already registered
    if profile_update.email and profile_update.email != current_user.email:
        existing_email = db.query(models.User).filter(models.User.email == profile_update.email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        current_user.email = profile_update.email

    # Hash new password if provided
    if profile_update.password:
        current_user.password = auth.get_password_hash(profile_update.password)

    db.commit()
    db.refresh(current_user)

    total_plans = db.query(models.StudyPlan).filter(models.StudyPlan.user_id == current_user.user_id).count()
    total_pdfs = db.query(models.PDFDocument).filter(models.PDFDocument.user_id == current_user.user_id).count()

    return schemas.ProfileOut(
        user_id=current_user.user_id,
        username=current_user.username,
        email=current_user.email,
        created_at=current_user.created_at,
        total_plans=total_plans,
        total_pdfs=total_pdfs
    )
