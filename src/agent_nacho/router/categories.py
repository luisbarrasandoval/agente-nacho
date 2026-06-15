from fastapi import APIRouter

from agent_nacho.repository import CATEGORIES

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
def get_categories():
    return CATEGORIES
