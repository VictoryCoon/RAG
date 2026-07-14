from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session, joinedload, selectinload
from models.product import Product, ProductPrice

class ProductRepository:
    # 목록 + 제품별 현재가 (상관 서브쿼리로 최신 1건 매칭)
    def list_with_current_price(self, db: Session, limit: int = 100):
        latest_at = (
            select(func.max(ProductPrice.PRICE_AT))
            .where(ProductPrice.PRODUCT_CODE == Product.PRODUCT_CODE)
            .correlate(Product)
            .scalar_subquery()
        )
        stmt = (
            select(Product, ProductPrice)
            .outerjoin(
                ProductPrice,
                (ProductPrice.PRODUCT_CODE == Product.PRODUCT_CODE)
                & (ProductPrice.PRICE_AT == latest_at),
            )
            .options(joinedload(Product.manufacturer))
            .order_by(Product.PRODUCT_CODE)
            .limit(limit)
        )
        return db.execute(stmt).all()        # [(Product, ProductPrice|None), ...]

    def get(self, db: Session, product_code: str) -> Product | None:
        stmt = (
            select(Product)
            .where(Product.PRODUCT_CODE == product_code)
            .options(
                joinedload(Product.manufacturer),
                selectinload(Product.attributes),
                selectinload(Product.resources),
            )
        )
        return db.scalars(stmt).one_or_none()

    def current_price(self, db: Session, product_code: str):
        stmt = (
            select(ProductPrice)
            .where(ProductPrice.PRODUCT_CODE == product_code)
            .order_by(desc(ProductPrice.PRICE_AT))
            .limit(1)
        )
        return db.scalars(stmt).first()

    def price_history(self, db: Session, product_code: str, limit: int = 30):
        stmt = (
            select(ProductPrice)
            .where(ProductPrice.PRODUCT_CODE == product_code)
            .order_by(desc(ProductPrice.PRICE_AT))
            .limit(limit)
        )
        return list(db.scalars(stmt).all())