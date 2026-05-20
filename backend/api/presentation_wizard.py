from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
from services.llm_service import generate_slides
from services.image_service import get_image
from services.ppt_service import create_ppt

router = APIRouter(prefix="/presentation", tags=["presentation"])


class PreviewRequest(BaseModel):
    text: str
    slide_count: int = 8
    language: str = "English"
    density: str = "balanced"
    tone: str = "professional"


class SlideItem(BaseModel):
    title: str
    bullets: List[str]
    image: Optional[str] = None


class ExportRequest(BaseModel):
    slides: List[SlideItem]
    template: str = "dark"


@router.post("/preview", response_model=List[SlideItem])
def preview(body: PreviewRequest):
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    slides = generate_slides(
        body.text,
        body.slide_count,
        body.language,
        body.density,
        body.tone
    )
    for slide in slides:
        slide["image"] = get_image(slide["title"] + " presentation")
    return slides


@router.post("/export")
def export(body: ExportRequest):
    slides_data = [s.model_dump() for s in body.slides]
    if body.template not in ("dark","light","ocean","forest","sunset","royal"):
        raise HTTPException(status_code=400, detail="Invalid template")
    file_path = create_ppt(slides_data, body.template)
    return FileResponse(
        file_path, filename="presentation.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
    )