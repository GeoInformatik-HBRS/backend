import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.bootstrap.application import create_app
from src.bootstrap.settings import ApplicationSettings, SmtpSettings
from src.use_cases.mail_sender import SendForwardMessageUseCase


def test_application_defaults() -> None:
    settings = ApplicationSettings()

    assert settings.app_host == "127.0.0.1"
    assert settings.app_port == 8000
    assert settings.log_level == "INFO"
    assert settings.cors_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_smtp_defaults_in_log_mode(monkeypatch) -> None:
    monkeypatch.setenv("SMTP_MODE", "log")

    settings = SmtpSettings()

    assert settings.smtp_mode == "log"
    assert settings.smtp_host is None
    assert settings.smtp_port == 25
    assert settings.smtp_from == "noreply@localhost"
    assert settings.smtp_timeout == 10


def test_environment_overrides(monkeypatch) -> None:
    monkeypatch.setenv("APP_HOST", "0.0.0.0")
    monkeypatch.setenv("APP_PORT", "9000")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("CORS_ORIGINS", " http://a.test , ,http://b.test ")
    monkeypatch.setenv("SMTP_MODE", "SMTP")
    monkeypatch.setenv("SMTP_HOST", "mailpit")
    monkeypatch.setenv("SMTP_PORT", "1025")
    monkeypatch.setenv("SMTP_FROM", "noreply@example.test")
    monkeypatch.setenv("SMTP_TIMEOUT", "2.5")

    app = ApplicationSettings()
    smtp = SmtpSettings()

    assert (app.app_host, app.app_port, app.log_level) == ("0.0.0.0", 9000, "DEBUG")
    assert app.cors_origins == ["http://a.test", "http://b.test"]
    assert (smtp.smtp_mode, smtp.smtp_host, smtp.smtp_port) == ("smtp", "mailpit", 1025)
    assert (smtp.smtp_from, smtp.smtp_timeout) == ("noreply@example.test", 2.5)


def test_env_file_is_read_and_environment_takes_precedence(monkeypatch, tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("APP_PORT=8100\nSMTP_MODE=smtp\nSMTP_HOST=from-file\nSMTP_PORT=2525\n", encoding="utf-8")
    monkeypatch.delenv("SMTP_MODE")
    monkeypatch.setenv("SMTP_HOST", "from-environment")

    app = ApplicationSettings(_env_file=env_file)
    smtp = SmtpSettings(_env_file=env_file)

    assert app.app_port == 8100
    assert smtp.smtp_mode == "smtp"
    assert smtp.smtp_port == 2525
    assert smtp.smtp_host == "from-environment"


def test_empty_cors_origins_allows_no_origin(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "")

    assert ApplicationSettings().cors_origins == []


def test_app_uses_cors_origins_from_settings(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5174")

    with TestClient(create_app()) as client:
        allowed = client.get("/health", headers={"Origin": "http://localhost:5174"})
        default = client.get("/health", headers={"Origin": "http://localhost:5173"})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5174"
    assert "access-control-allow-origin" not in default.headers


def test_smtp_mode_is_the_default(monkeypatch) -> None:
    monkeypatch.delenv("SMTP_MODE")
    monkeypatch.setenv("SMTP_HOST", "mailpit")

    assert SmtpSettings().smtp_mode == "smtp"


@pytest.mark.parametrize("host", [None, "", "   "], ids=["unset", "empty", "blank"])
def test_smtp_mode_without_host_is_rejected(monkeypatch, host) -> None:
    monkeypatch.delenv("SMTP_MODE")
    if host is not None:
        monkeypatch.setenv("SMTP_HOST", host)

    with pytest.raises(ValidationError, match="SMTP_HOST is required"):
        SmtpSettings()
    # the sender refuses to start, so nothing can be answered with 204
    with pytest.raises(ValidationError):
        SendForwardMessageUseCase()


@pytest.mark.parametrize(
    "name, value",
    [
        ("APP_PORT", "0"),
        ("APP_PORT", "70000"),
        ("APP_PORT", "abc"),
        ("APP_HOST", ""),
        ("LOG_LEVEL", "LOUD"),
    ],
)
def test_invalid_application_settings_are_rejected(monkeypatch, name, value) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        ApplicationSettings()


@pytest.mark.parametrize(
    "name, value",
    [
        ("SMTP_MODE", "mail"),
        ("SMTP_PORT", "0"),
        ("SMTP_PORT", "x"),
        ("SMTP_FROM", "noreply"),
        ("SMTP_TIMEOUT", "0"),
        ("SMTP_TIMEOUT", "-1"),
    ],
)
def test_invalid_smtp_settings_are_rejected(monkeypatch, name, value) -> None:
    monkeypatch.setenv("SMTP_HOST", "mailpit")
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        SmtpSettings()


def test_settings_are_not_cached(monkeypatch) -> None:
    monkeypatch.setenv("APP_PORT", "8001")
    first = ApplicationSettings()
    monkeypatch.setenv("APP_PORT", "8002")

    assert (first.app_port, ApplicationSettings().app_port) == (8001, 8002)
