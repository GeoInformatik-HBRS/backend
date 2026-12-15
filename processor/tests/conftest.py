import os

from src.bootstrap.settings import ApplicationSettings, SmtpSettings

SETTINGS_VARIABLES = (
    "APP_HOST",
    "APP_PORT",
    "LOG_LEVEL",
    "CORS_ORIGINS",
    "SMTP_MODE",
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_FROM",
    "SMTP_TIMEOUT",
)

# Tests never read a developer's processor/.env or shell settings. This runs
# before the test modules import the app, so the module-level report use case
# is created in explicit log mode. Tests that need other values set them with
# monkeypatch or pass settings objects directly.
for settings_class in (ApplicationSettings, SmtpSettings):
    settings_class.model_config["env_file"] = None
for name in SETTINGS_VARIABLES:
    os.environ.pop(name, None)
os.environ["SMTP_MODE"] = "log"
