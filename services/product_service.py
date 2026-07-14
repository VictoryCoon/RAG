from sqlalchemy.orm import Session
from core.logging import log
from repos.product_repo import ProductRepository


class ProductService:
    def __init__(self) -> None:
        self.repo = ProductRepository()

    def get_product_list(self, db: Session):
        return self.repo.list_with_current_price(db)     # [(Product, ProductPrice|None)]

    def get_product_detail(self, db: Session, product_code: str):
        product = self.repo.get(db, product_code)
        if product is None:
            return None
        log.info("제품 상세 조회: {}", product_code)
        return {
            "product": product,
            "current_price": self.repo.current_price(db, product_code),
            "price_history": self.repo.price_history(db, product_code),
        }