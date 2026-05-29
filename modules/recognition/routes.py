from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.ai_client import AIClientError
from infrastructure.database.session import get_db
from modules.recognition import service
from modules.recognition.schemas import ConfirmRequest, ConfirmResponse, RecognizeResponse

recognize_router = APIRouter()
confirm_router = APIRouter()


@recognize_router.post("/recognition", response_model=RecognizeResponse)
async def recognize_face(
    image: UploadFile = File(...),
    camera_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        image_bytes = await image.read()

        if camera_id == "":
            camera_id = None

        return await service.recognize_face(
            db=db,
            image_bytes=image_bytes,
            camera_id=camera_id,
            filename=image.filename or "image.jpg",
            content_type=image.content_type or "image/jpeg",
        )
    except AIClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except HTTPException:
        raise


@confirm_router.post("/recognition/confirm", response_model=ConfirmResponse)
async def confirm_recognition(
    req: ConfirmRequest,
    db: AsyncSession = Depends(get_db),
):
    return await service.confirm_recognition(db=db, req=req)
