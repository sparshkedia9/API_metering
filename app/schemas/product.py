"""
Pydantic schema for products returned by the protected API (/api/v1/products).
"""

from pydantic import BaseModel


class ProductResponse(BaseModel):
    id: int
    name: str
    description: str
    price: float
    category: str
    in_stock: bool
