"""
Sample "product" API: the data that API key holders are allowed to access.

    GET /api/v1/products               -> list all products
    GET /api/v1/products/{product_id}  -> one product

The products are hard-coded sample data. The point of this project is the
API key checking and metering in FRONT of these endpoints, not the products.

Both endpoints require a valid, active API key:
    Authorization: Bearer amk_...
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_current_api_key
from app.models.api_key import ApiKey
from app.schemas.product import ProductResponse

# "/v1" = version 1 of our public API. If we ever make breaking changes,
# they would go in "/v2" so programs written for "/v1" keep working.
router = APIRouter(prefix="/v1/products", tags=["Products (v1)"])

# Sample data: a plain Python list of dictionaries
PRODUCTS = [
    {
        "id": 1,
        "name": "Wireless Mouse",
        "description": "Ergonomic 2.4GHz wireless mouse",
        "price": 799.0,
        "category": "Electronics",
        "in_stock": True,
    },
    {
        "id": 2,
        "name": "Mechanical Keyboard",
        "description": "Compact keyboard with blue switches",
        "price": 3499.0,
        "category": "Electronics",
        "in_stock": True,
    },
    {
        "id": 3,
        "name": "Notebook",
        "description": "A5 ruled notebook, 200 pages",
        "price": 149.0,
        "category": "Stationery",
        "in_stock": True,
    },
    {
        "id": 4,
        "name": "Water Bottle",
        "description": "Insulated steel bottle, 750 ml",
        "price": 599.0,
        "category": "Home",
        "in_stock": False,
    },
    {
        "id": 5,
        "name": "Desk Lamp",
        "description": "LED desk lamp with adjustable brightness",
        "price": 1299.0,
        "category": "Home",
        "in_stock": True,
    },
]


@router.get("", response_model=list[ProductResponse])
def list_products(api_key: ApiKey = Depends(get_current_api_key)):
    # If we get here, get_current_api_key already accepted the key.
    # api_key (and api_key.user) is not used yet; Phase 5 (usage metering)
    # will use it to record which key made this request.
    return PRODUCTS


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    api_key: ApiKey = Depends(get_current_api_key),
):
    # The API key is checked BEFORE this code runs, so callers without a
    # valid key get 401 and learn nothing about which products exist.

    # Look through the list for a product with this id
    for product in PRODUCTS:
        if product["id"] == product_id:
            return product

    # The loop finished without finding it
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Product not found",
    )
