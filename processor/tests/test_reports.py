import pytest
from fastapi.testclient import TestClient

from src.bootstrap.application import create_app


VALID_PAYLOAD = {
    "category": "overflowing_public_bin",
    "description": "Der Mülleimer ist voll und es liegt Müll daneben..",
    "location": {"lat": 50.77, "lon": 7.19},
}

VALID_PAYLOAD_WITHOUT_LOCATION = {
    "category": "overflowing_public_bin",
    "description": "Der Mülleimer ist voll und es liegt Müll daneben..",
}

VALID_PAYLOAD_WITHOUT_DESCRIPTION = {
    "category": "overflowing_public_bin",
    "location": {"lat": 50.77, "lon": 7.19},
}


@pytest.fixture
def report_client():
    with TestClient(create_app()) as test_client:
        yield test_client


# 204-Tests


def test_create_report_with_valid_data_returns_204(report_client) -> None:
    response = report_client.post("/reports", json=VALID_PAYLOAD)

    assert response.status_code == 204


def test_create_report_with_category_other_returns_204(report_client) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "category": "other"})

    assert response.status_code == 204


def test_create_report_with_valid_data_without_location_returns_204(report_client) -> None:
    response = report_client.post("/reports", json=VALID_PAYLOAD_WITHOUT_LOCATION)
    
    assert response.status_code == 204


@pytest.mark.parametrize(
    "description",
    ["x", "x" * 1000, "  " + "x" * 1000 + "  "],
    ids=["length_one", "length_1000", "length_1000_with_spaces"],
)
def test_create_report_with_valid_description_returns_204(report_client, description: str) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "description": description})

    assert response.status_code == 204


@pytest.mark.parametrize(
    "location",
    [
        {"lat": -90.0, "lon": 7.19},
        {"lat": 90.0, "lon": 7.19},
        {"lat": 50.77, "lon": -180.0},
        {"lat": 50.77, "lon": 180.0},
    ],
    ids=["lat_min", "lat_max", "lon_min", "lon_max"],
)
def test_create_report_with_valid_location_returns_204(report_client, location: dict) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "location": location})

    assert response.status_code == 204


# 422-Tests


def test_create_report_without_description_returns_422(report_client) -> None:
    response = report_client.post("/reports", json=VALID_PAYLOAD_WITHOUT_DESCRIPTION)
    
    assert response.status_code == 422


@pytest.mark.parametrize(
    "description",
    [
        "",
        "   ",
        "x" * 1001,
    ],
    ids=["empty", "empty_spaces", "too_long"],
)
def test_create_report_with_invalid_description_returns_422(report_client, description: str) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "description": description})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "location",
    [
        {"lat": -90.01, "lon": 7.19},
        {"lat": 90.01, "lon": 7.19},
        {"lat": 50.77, "lon": -180.01},
        {"lat": 50.77, "lon": 180.01},
        {"lat": 50.77},
        {"lon": 7.19},
        {},
    ],
    ids=[
        "lat_below_min",
        "lat_above_max",
        "lon_below_min",
        "lon_above_max",
        "only_lat",
        "only_lon",
        "empty",
    ],
)
def test_create_report_with_invalid_location_returns_422(report_client, location: dict) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "location": location})

    assert response.status_code == 422


def test_create_report_without_required_data_returns_422(report_client) -> None:
    response = report_client.post("/reports", json={})
        
    assert response.status_code == 422


# 400-Tests


def test_create_report_with_unknown_category_returns_400(report_client) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "category": "unknown_category"})
                                          
    assert response.status_code == 400
    assert response.json() == {"detail": "Unsupported category"}
