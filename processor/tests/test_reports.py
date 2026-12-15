import json
import logging
import smtplib

import pytest
from fastapi.testclient import TestClient

import src.api.reports as reports_api
from src.bootstrap.application import create_app
from src.use_cases.compose_report_email import ComposeReportEmailUseCase
from src.use_cases.mail_sender import SendForwardMessageUseCase
from src.use_cases.process_report import ProcessReportUseCase
from src.use_cases.validate_location import PATH_TO_BOUNDARY

# H-BRS campus, Grantham-Allee 20, Sankt Augustin (inside the supported area)
INSIDE = {"lat": 50.7802269, "lon": 7.1825404}
# Bonn, Münsterplatz (outside the supported area)
OUTSIDE = {"lat": 50.7343, "lon": 7.0997}

VALID_PAYLOAD = {
    "category": "overflowing_public_bin",
    "description": "Der Mülleimer ist voll und es liegt Müll daneben..",
    "location": INSIDE,
}

VALID_PAYLOAD_WITHOUT_LOCATION = {
    "category": "overflowing_public_bin",
    "description": "Der Mülleimer ist voll und es liegt Müll daneben..",
}

VALID_PAYLOAD_WITHOUT_DESCRIPTION = {
    "category": "overflowing_public_bin",
    "location": INSIDE,
}

OUTSIDE_AREA_DETAIL = "Der gewählte Standort liegt außerhalb von Sankt Augustin."


class FakeSMTP:
    """Replaces smtplib.SMTP; records sent messages or raises an error"""

    def __init__(self, error: Exception | None = None) -> None:
        self.messages = []
        self.connections = 0
        self._error = error

    def __call__(self, host, port, timeout) -> "FakeSMTP":
        self.connections += 1
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def send_message(self, msg):
        if self._error is not None:
            raise self._error
        self.messages.append(msg)


@pytest.fixture
def smtp(monkeypatch) -> FakeSMTP:
    """Real-send mode against a fake SMTP server."""
    monkeypatch.setenv("SMTP_MODE", "smtp")
    monkeypatch.setenv("SMTP_HOST", "smtp.test")
    monkeypatch.setenv("SMTP_PORT", "2525")
    monkeypatch.setenv("SMTP_FROM", "noreply@example.test")
    fake = FakeSMTP()
    monkeypatch.setattr(
        reports_api,
        "usecase",
        ProcessReportUseCase(sender=SendForwardMessageUseCase(fake)),
    )
    return fake


@pytest.fixture
def report_client(smtp):
    with TestClient(create_app()) as test_client:
        yield test_client


# 204-Tests


def test_create_report_with_valid_data_returns_204(report_client, smtp) -> None:
    response = report_client.post("/reports", json=VALID_PAYLOAD)

    assert response.status_code == 204
    assert response.content == b""
    assert len(smtp.messages) == 1

    msg = smtp.messages[0]
    body = msg.get_body().get_content()
    assert msg["To"] == "waste-department@example.test"
    assert msg["From"] == "noreply@example.test"
    assert msg["Subject"] == "Neue Meldung: overflowing_public_bin"
    assert "Kategorie: overflowing_public_bin" in body
    assert VALID_PAYLOAD["description"] in body
    assert "Breitengrad: 50.7802269" in body
    assert "Längengrad: 7.1825404" in body
    assert "https://www.openstreetmap.org/?mlat=50.7802269&mlon=7.1825404#map=18/50.7802269/7.1825404" in body


def test_create_report_with_category_other_returns_204(report_client, smtp) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "category": "other"})

    assert response.status_code == 204
    assert smtp.messages[0]["To"] == "general-department@example.test"


@pytest.mark.parametrize(
    "description",
    ["x", "x" * 1000, "  " + "x" * 1000 + "  "],
    ids=["length_one", "length_1000", "length_1000_with_spaces"],
)
def test_create_report_with_valid_description_returns_204(report_client, smtp, description: str) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "description": description})

    assert response.status_code == 204
    assert "\n" + description.strip() + "\n" in smtp.messages[0].get_body().get_content()


def test_create_report_on_boundary_vertex_returns_204(report_client, smtp) -> None:
    with open(PATH_TO_BOUNDARY, encoding="utf-8") as f:
        lon, lat = json.load(f)["features"][0]["geometry"]["coordinates"][0][0]

    response = report_client.post("/reports", json={**VALID_PAYLOAD, "location": {"lat": lat, "lon": lon}})

    assert response.status_code == 204
    assert len(smtp.messages) == 1


def test_log_only_mode_sends_nothing_and_warns(monkeypatch, caplog) -> None:
    monkeypatch.setenv("SMTP_MODE", "log")
    fake = FakeSMTP()
    monkeypatch.setattr(reports_api, "usecase", ProcessReportUseCase(sender=SendForwardMessageUseCase(fake)))
    caplog.set_level(logging.INFO)

    with TestClient(create_app()) as client:
        response = client.post("/reports", json=VALID_PAYLOAD)

    assert response.status_code == 204
    assert fake.connections == 0
    assert "email was NOT sent" in caplog.text
    assert VALID_PAYLOAD["description"] not in caplog.text


# 422-Tests


def test_create_report_without_location_returns_422(report_client, smtp) -> None:
    response = report_client.post("/reports", json=VALID_PAYLOAD_WITHOUT_LOCATION)

    assert response.status_code == 422
    assert smtp.connections == 0


def test_create_report_with_null_location_returns_422(report_client) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "location": None})

    assert response.status_code == 422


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
def test_create_report_with_invalid_description_returns_422(report_client, smtp, description: str) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "description": description})

    assert response.status_code == 422
    assert smtp.connections == 0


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
        {"lat": "abc", "lon": 7.19},
    ],
    ids=[
        "lat_below_min",
        "lat_above_max",
        "lon_below_min",
        "lon_above_max",
        "only_lat",
        "only_lon",
        "empty",
        "lat_not_a_number",
    ],
)
def test_create_report_with_invalid_location_returns_422(report_client, smtp, location: dict) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "location": location})

    assert response.status_code == 422
    assert smtp.connections == 0


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_create_report_with_non_finite_coordinate_returns_422(report_client, smtp, value: str) -> None:
    body = (
        '{"category": "street_damage", "description": "Loch", '
        '"location": {"lat": ' + value + ', "lon": 7.18}}'
    )
    response = report_client.post("/reports", content=body, headers={"Content-Type": "application/json"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "location", "lat"]
    assert smtp.connections == 0


def test_create_report_without_required_data_returns_422(report_client) -> None:
    response = report_client.post("/reports", json={})

    assert response.status_code == 422


# 400-Tests


def test_create_report_with_unknown_category_returns_400(report_client, smtp) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "category": "unknown_category"})

    assert response.status_code == 400
    assert response.json() == {"detail": "Unsupported category"}
    assert smtp.connections == 0


@pytest.mark.parametrize(
    "location",
    [
        OUTSIDE,
        {"lat": INSIDE["lon"], "lon": INSIDE["lat"]},
        {"lat": -90.0, "lon": 7.19},
        {"lat": 90.0, "lon": 7.19},
        {"lat": 50.77, "lon": -180.0},
        {"lat": 50.77, "lon": 180.0},
    ],
    ids=["bonn", "swapped_lat_lon", "lat_min", "lat_max", "lon_min", "lon_max"],
)
def test_create_report_outside_area_returns_400(report_client, smtp, location: dict) -> None:
    response = report_client.post("/reports", json={**VALID_PAYLOAD, "location": location})

    assert response.status_code == 400
    assert response.json() == {"detail": OUTSIDE_AREA_DETAIL}
    assert smtp.connections == 0


# 503-Tests


@pytest.mark.parametrize(
    "error",
    [
        smtplib.SMTPRecipientsRefused({"waste-department@example.test": (550, b"rejected")}),
        smtplib.SMTPServerDisconnected("gone"),
        ConnectionRefusedError("refused"),
    ],
    ids=["recipient_refused", "disconnected", "connection_refused"],
)
def test_create_report_with_forwarding_failure_returns_503(monkeypatch, error) -> None:
    monkeypatch.setenv("SMTP_MODE", "smtp")
    monkeypatch.setenv("SMTP_HOST", "smtp.test")
    fake = FakeSMTP(error=error)
    monkeypatch.setattr(reports_api, "usecase", ProcessReportUseCase(sender=SendForwardMessageUseCase(fake)))

    with TestClient(create_app()) as client:
        response = client.post("/reports", json=VALID_PAYLOAD)

    assert response.status_code == 503
    assert response.json() == {"detail": "Die Meldung konnte nicht weitergeleitet werden."}
    assert "example.test" not in response.text
    assert "smtp" not in response.text.lower()


# 500-Tests


def test_department_without_recipient_returns_500(monkeypatch, tmp_path, smtp) -> None:
    composer = ComposeReportEmailUseCase()
    composer._recipients = {"technical_department": "technical-department@example.test"}
    monkeypatch.setattr(
        reports_api,
        "usecase",
        ProcessReportUseCase(composer=composer, sender=SendForwardMessageUseCase(smtp)),
    )

    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.post("/reports", json=VALID_PAYLOAD)

    assert response.status_code == 500
    assert smtp.connections == 0
