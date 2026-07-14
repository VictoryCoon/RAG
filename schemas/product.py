from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class ManufacturerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    MANUFACTURER_CODE: str
    MANUFACTURER_NAME: str

class ProductResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    RESOURCE_ID: str
    RESOURCE_NAME: str
    RESOURCE_TYPE: str
    RESOURCE_URL: str
    DESCRIPTION: str | None = None

class ProductAttributeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ATTRIBUTE_CODE: str
    ATTRIBUTE_NAME: str
    ATTRIBUTE_VALUE: str
    ATTRIBUTE_UNIT: str | None = None

class ProductListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    PRODUCT_CODE: str
    PRODUCT_NAME: str
    PRODUCT_CATEGORY: str
    MANUFACTURER_CODE: str

class ProductPriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    PRICE_AT: datetime
    PRICE: Decimal
    CURRENCY: str

class ProductDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    PRODUCT_CODE: str
    PRODUCT_NAME: str
    PRODUCT_CATEGORY: str
    DESCRIPTION: str | None = None
    manufacturer: ManufacturerOut | None = None
    attributes: list[ProductAttributeOut] = []
    resources: list[ProductResourceOut] = []
    current_price: ProductPriceOut | None = None
    price_history: list[ProductPriceOut] = []

