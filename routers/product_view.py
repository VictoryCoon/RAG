from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from core.database import DB
from services.product_service import ProductService
from schemas.product import ProductDetail, ProductPriceOut

router = APIRouter()
templates = Jinja2Templates(directory="views")
service = ProductService()

# 메인 — 제품 목록 + 현재가
@router.get("/", response_class=HTMLResponse)
def main_page(request: Request, db: Session = Depends(DB)):
    rows = service.get_product_list(db)
    return templates.TemplateResponse(request, "main.html", {"rows": rows})


# 제품 상세 — 정보 + 현재가 + 시세 추이
@router.get("/products/{product_code}", response_class=HTMLResponse)
def product_page(request: Request, product_code: str, db: Session = Depends(DB)):
    data = service.get_product_detail(db, product_code)
    if data is None:
        raise HTTPException(status_code=404, detail="product not found")
    return templates.TemplateResponse(request, "product.html", data)


# JSON API (선택) — 가격 포함 상세
@router.get("/api/products/{product_code}", response_model=ProductDetail)
def api_product_detail(product_code: str, db: Session = Depends(DB)):
    data = service.get_product_detail(db, product_code)
    if data is None:
        raise HTTPException(status_code=404, detail="product not found")
    detail = ProductDetail.model_validate(data["product"])
    cp = data["current_price"]
    detail.current_price = ProductPriceOut.model_validate(cp) if cp else None
    detail.price_history = [ProductPriceOut.model_validate(p) for p in data["price_history"]]
    return detail