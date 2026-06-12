import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from .. import models, schemas, auth
from ..services.pdf_service import PDFService

router = APIRouter(prefix="/api/pdf", tags=["PDF Intelligence (RAG)"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_PDF_SIZE = 10 * 1024 * 1024  # 10 MB in bytes
MAX_PDF_COUNT = 5

@router.post("/upload", response_model=schemas.PDFDocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # 1. Enforce max 5 PDFs per user limit
    pdf_count = db.query(models.PDFDocument).filter(models.PDFDocument.user_id == current_user.user_id).count()
    if pdf_count >= MAX_PDF_COUNT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum limit of {MAX_PDF_COUNT} PDF files reached. Please delete an existing file first."
        )

    # 2. Check file type (must be PDF)
    if not file.filename.lower().endswith('.pdf') and file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF documents are supported."
        )

    # 3. Read content and enforce size limits
    content = await file.read()
    if len(content) > MAX_PDF_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the 10 MB limit."
        )

    # 4. Generate unique filename and save to uploads folder
    safe_filename = f"user_{current_user.user_id}_{int(os.getpid())}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)
    
    with open(file_path, "wb") as buffer:
        buffer.write(content)

    # 5. Extract text from the PDF
    try:
        extracted_text = PDFService.extract_text_from_pdf(file_path)
    except Exception as e:
        # Clean up file on failure
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to parse PDF: {e}"
        )

    # 6. Save PDF document metadata to database
    db_pdf = models.PDFDocument(
        user_id=current_user.user_id,
        filename=file.filename,
        file_path=file_path,
        extracted_text=extracted_text
    )
    db.add(db_pdf)
    db.commit()
    db.refresh(db_pdf)
    
    return db_pdf

@router.get("", response_model=List[schemas.PDFDocumentOut])
def get_user_pdfs(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return db.query(models.PDFDocument).filter(models.PDFDocument.user_id == current_user.user_id).all()

@router.post("/ask", response_model=schemas.PDFAnswer)
def ask_pdf_question(
    payload: schemas.PDFQuestion,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # Retrieve PDF
    query = db.query(models.PDFDocument).filter(models.PDFDocument.user_id == current_user.user_id)
    if payload.doc_id:
        pdf_doc = query.filter(models.PDFDocument.doc_id == payload.doc_id).first()
    else:
        # Default to the most recently uploaded PDF
        pdf_doc = query.order_by(models.PDFDocument.uploaded_at.desc()).first()

    if not pdf_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No PDF document found. Please upload one first."
        )

    # Run RAG Query
    result = PDFService.query_pdf(payload.question, pdf_doc.extracted_text)
    return schemas.PDFAnswer(
        answer=result["answer"],
        source_reference=result["source_reference"]
    )

@router.post("/summarise", response_model=schemas.PDFAnswer)
def summarize_pdf(
    payload: schemas.PDFQuestion, # Reuse schema to optionally pass doc_id/options
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    query = db.query(models.PDFDocument).filter(models.PDFDocument.user_id == current_user.user_id)
    if payload.doc_id:
        pdf_doc = query.filter(models.PDFDocument.doc_id == payload.doc_id).first()
    else:
        # Default to latest
        pdf_doc = query.order_by(models.PDFDocument.uploaded_at.desc()).first()

    if not pdf_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No PDF document found. Please upload one first."
        )

    summary_text = PDFService.generate_summary(pdf_doc.extracted_text)
    return schemas.PDFAnswer(
        answer=summary_text,
        source_reference=None
    )

@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pdf(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    pdf_doc = db.query(models.PDFDocument).filter(
        models.PDFDocument.doc_id == doc_id,
        models.PDFDocument.user_id == current_user.user_id
    ).first()

    if not pdf_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF file not found"
        )

    # Delete physical file
    if pdf_doc.file_path and os.path.exists(pdf_doc.file_path):
        try:
            os.remove(pdf_doc.file_path)
        except Exception as e:
            print(f"Error removing file from disk: {e}")

    # Delete DB record
    db.delete(pdf_doc)
    db.commit()
    return None
