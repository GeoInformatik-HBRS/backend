from fastapi import APIRouter

from src.use_cases.get_territory import GetTerritoryUseCase

router = APIRouter()
usecase = GetTerritoryUseCase()


@router.get("/territory")
def territory() -> dict:
    return usecase.execute()