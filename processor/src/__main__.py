"""Start the backend with Uvicorn: `python -m src [--reload]` from processor/.

Host, port and log level come from ApplicationSettings (APP_HOST, APP_PORT,
LOG_LEVEL). `--reload` restarts the server on source changes (local only).
"""

import sys

import uvicorn

from src.bootstrap.settings import ApplicationSettings


def main(argv: list[str]) -> None:
    settings = ApplicationSettings()
    uvicorn.run(
        "src.main:app",
        host=settings.app_host,
        port=settings.app_port,
        log_level=settings.log_level.lower(),
        reload="--reload" in argv,
    )


if __name__ == "__main__":
    main(sys.argv[1:])
