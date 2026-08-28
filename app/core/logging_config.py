import logging
import os
from logging.handlers import RotatingFileHandler

from app.core.config import settings

def setup_logging() -> None:
    os.makedirs(
        os.path.dirname(settings.LOG_FILE),
        exist_ok= True
    )

    log_level = getattr(
        logging, 
        settings.LOG_LEVEL.upper(),
        logging.INFO
    )

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        settings.LOG_FILE,
        maxBytes= 5 * 1024 * 1024,
        backupCount= 5, 
        encoding= "utf-8"
    )
    file_handler.setFormatter(formatter)

    root_logger = logging.getLogger()

    root_logger.setLevel(log_level)

    if not root_logger.handlers:
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)

def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)