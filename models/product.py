from datetime import datetime
from decimal import Decimal
from core.database import Base
from sqlalchemy import Text, String, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Manufacturer(Base):
    __tablename__ = "MANUFACTURER"
    MANUFACTURER_CODE: Mapped[str] = mapped_column(String(64), primary_key=True)
    MANUFACTURER_NAME: Mapped[str] = mapped_column(String(64))
    products: Mapped[list["Product"]] = relationship(back_populates="manufacturer")

class Product(Base):
    __tablename__ = "PRODUCT"
    PRODUCT_CODE: Mapped[str] = mapped_column(String(64), primary_key=True)
    PRODUCT_NAME: Mapped[str] = mapped_column(String(256))
    MANUFACTURER_CODE: Mapped[str] = mapped_column(String(64), ForeignKey("MANUFACTURER.MANUFACTURER_CODE"))
    PRODUCT_CATEGORY: Mapped[str] = mapped_column(String(32))
    DESCRIPTION: Mapped[str|None] = mapped_column(Text)
    manufacturer: Mapped["Manufacturer"] = relationship(back_populates="products")
    resources: Mapped[list["ProductResource"]] = relationship(back_populates="product", cascade="all, delete-orphan")
    attributes: Mapped[list["ProductAttribute"]] = relationship(back_populates="product", cascade="all, delete-orphan")
    prices: Mapped[list["ProductPrice"]] = relationship(back_populates="product", cascade="all, delete-orphan", order_by="ProductPrice.PRICE_AT.desc()")

class ProductResource(Base):
    __tablename__ = "PRODUCT_RESOURCE"
    PRODUCT_CODE: Mapped[str] = mapped_column(String(64), ForeignKey("PRODUCT.PRODUCT_CODE"), primary_key=True)
    RESOURCE_ID: Mapped[str] = mapped_column(String(64), primary_key=True)
    RESOURCE_NAME: Mapped[str] = mapped_column(String(128))
    RESOURCE_TYPE: Mapped[str] = mapped_column(String(16))
    RESOURCE_URL: Mapped[str] = mapped_column(String(512))
    DESCRIPTION: Mapped[str|None] = mapped_column(Text)
    product: Mapped["Product"] = relationship(back_populates="resources")   

class ProductAttribute(Base):
    __tablename__ = "PRODUCT_ATTRIBUTE"
    PRODUCT_CODE: Mapped[str] = mapped_column(String(64), ForeignKey("PRODUCT.PRODUCT_CODE"), primary_key=True)
    ATTRIBUTE_CODE: Mapped[str] = mapped_column(String(64), primary_key=True)
    ATTRIBUTE_NAME: Mapped[str] = mapped_column(String(64))
    ATTRIBUTE_VALUE: Mapped[str] = mapped_column(String(256))
    ATTRIBUTE_UNIT: Mapped[str|None] = mapped_column(String(16))
    product: Mapped["Product"] = relationship(back_populates="attributes")

class ProductPrice(Base):
    __tablename__ = "PRODUCT_PRICE"
    PRODUCT_CODE: Mapped[str] = mapped_column(String(64), ForeignKey("PRODUCT.PRODUCT_CODE"), primary_key=True)
    PRICE_AT: Mapped[datetime] = mapped_column(DateTime, primary_key=True)   # 시세 시점 (복합 PK)
    PRICE: Mapped[Decimal] = mapped_column(Numeric(18, 2))                   # 금액은 DECIMAL!
    CURRENCY: Mapped[str] = mapped_column(String(3), default="KRW")
    product: Mapped["Product"] = relationship(back_populates="prices")