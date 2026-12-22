import json
from pathlib import Path

from src.use_cases.validate_location import PATH_TO_BOUNDARY


class GetTerritoryUseCase:
    def __init__(self, boundary_path: Path = PATH_TO_BOUNDARY) -> None:
        self._boundary_path = boundary_path

    def execute(self) -> dict:
        with open(self._boundary_path, encoding="utf-8") as f:
            return json.load(f)