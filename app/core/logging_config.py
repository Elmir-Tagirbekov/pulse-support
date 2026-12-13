import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging():

    logs_directory = Path("logs")
    logs_directory.mkdir(exist_ok=True)

    log_file = logs_directory / "pulse_support.log"

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
        handlers=[
            logging.StreamHandler(),
            RotatingFileHandler(
                log_file,
                maxBytes=5 * 1024 * 1024,
                backupCount=3,
                encoding="utf-8"
            )
        ],
        force=True
    )

    logging.info("Logging system initialized.")