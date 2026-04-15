from datetime import date, datetime, timezone
from enum import StrEnum
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel


class Certification(StrEnum):
    CONVENTIONAL = "konventionell"
    EU_BIO = "EU-Bio"
    DEMETER = "Demeter"
    BIOLAND = "Bioland"
    NATURLAND = "Naturland"
    FAIRTRADE = "Fairtrade"


class QuantityUnit(StrEnum):
    GRAM = "g"
    KILOGRAM = "kg"
    MILLILITER = "ml"
    LITER = "L"
    PIECE = "Stück"


class ProductGroup(SQLModel, table=True):
    __tablename__ = "product_group"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    products: list["Product"] = Relationship(back_populates="group")


class Product(SQLModel, table=True):
    __tablename__ = "product"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    certification: Certification = Certification.CONVENTIONAL
    quantity_amount: float
    quantity_unit: QuantityUnit = QuantityUnit.GRAM
    store: Optional[str] = None
    price: float
    price_per_100: Optional[float] = None
    purchase_date: Optional[date] = None
    notes: Optional[str] = None
    group_id: Optional[int] = Field(default=None, foreign_key="product_group.id")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    group: Optional[ProductGroup] = Relationship(back_populates="products")
