import json

from fastapi.testclient import TestClient

from src.main import app
from src.use_cases.get_territory import GetTerritoryUseCase
from src.use_cases.validate_location import PATH_TO_BOUNDARY


def test_get_territory_use_case():
    with open(PATH_TO_BOUNDARY, encoding="utf-8") as f:
        expected = json.load(f)

    result = GetTerritoryUseCase().execute()

    assert result == expected


def test_territory_endpoint():
    client = TestClient(app)

    response = client.get("/territory")

    assert response.status_code == 200

    with open(PATH_TO_BOUNDARY, encoding="utf-8") as f:
        expected = json.load(f)

    assert response.json() == expected