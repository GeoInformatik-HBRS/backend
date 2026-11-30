import pytest
from fastapi.testclient import TestClient

from src.bootstrap.application import create_app


def test_create_report_with_valid_data_returns_204() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 50.7802269, "lon": 7.1825404}})
    
    assert response.status_code == 204


def test_create_report_with_category_other_returns_204() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "other", "description": "Hier ist Graffiti an der Wand neben dem Eingang", "location": {"lat": 50.7802269, "lon": 7.1825404}})
        
    assert response.status_code == 204


def test_create_report_with_valid_data_without_location_returns_204() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben.."})
    
    assert response.status_code == 204


def test_create_report_without_description_returns_422() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "overflowing_public_bin"})

        
    assert response.status_code == 422


def test_create_report_with_empty_description_returns_422() -> None:
    with TestClient(create_app()) as client:
        response_empty = client.post("/reports", json={"category": "overflowing_public_bin", "description": ""})
        response_space = client.post("/reports", json={"category": "overflowing_public_bin", "description": "   "})


    assert response_empty.status_code == 422
    assert response_space.status_code == 422


def test_create_report_with_valid_long_description_returns_204() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "overflowing_public_bin", "description": "x" * 1000})


    assert response.status_code == 204


def test_create_report_with_valid_long_description_and_space_returns_204() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "overflowing_public_bin", "description": "x" * 1000 + " "})


    assert response.status_code == 204


def test_create_report_with_too_long_description_returns_422() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "overflowing_public_bin", "description": "x" * 1001})


    assert response.status_code == 422


def test_create_report_with_invalid_location_returns_422() -> None:
    with TestClient(create_app()) as client:
        response_lat_small = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": -91.0, "lon": 0.0}})
        response_lat_big = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 91.0, "lon": 0.0}})
        response_lon_small = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 0.0, "lon": -181.0}})
        response_lon_big = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 0.0, "lon": 181.0}})

    assert response_lat_small.status_code == 422
    assert response_lat_big.status_code == 422
    assert response_lon_small.status_code == 422
    assert response_lon_big.status_code == 422


def test_create_report_with_valid_location_returns_204() -> None:
    with TestClient(create_app()) as client:
        response_lat_small = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": -90.0, "lon": 0.0}})
        response_lat_big = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 90.0, "lon": 0.0}})
        response_lon_small = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 0.0, "lon": -180.0}})
        response_lon_big = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 0.0, "lon": 180.0}})

    assert response_lat_small.status_code == 204
    assert response_lat_big.status_code == 204
    assert response_lon_small.status_code == 204
    assert response_lon_big.status_code == 204


def test_create_report_with_incomplete_location_returns_422() -> None:
    with TestClient(create_app()) as client:
        response_lat = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lat": 50.7802269}})
        response_lon = client.post("/reports", json={"category": "overflowing_public_bin", "description": "Der Mülleimer ist voll und es liegt Müll daneben..", "location": {"lon": 50.7802269}})
    
    assert response_lat.status_code == 422
    assert response_lon.status_code == 422


def test_create_report_with_unknown_category_returns_400() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={"category": "unknown_category", "description": "Hier ist Graffiti an der Wand neben dem Eingang", "location": {"lat": 50.7802269, "lon": 7.1825404}})
        
    assert response.status_code == 400
    assert response.json() == {"detail": "Unsupported category"}


def test_create_report_without_required_data_returns_422() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reports", json={})
        
    assert response.status_code == 422
