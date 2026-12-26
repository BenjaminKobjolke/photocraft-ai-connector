"""The only place that touches `logging`. Logs go to stderr: stdout belongs to a command's result."""

import logging

_logger = logging.getLogger("photocraft_connector")


class AppLogger:
    @staticmethod
    def configure(level: str) -> None:
        """Called by the command line only; a project that imports the package keeps its own logging setup."""
        logging.basicConfig(format="%(levelname)s %(message)s")
        _logger.setLevel(level)

    @staticmethod
    def info(message: str) -> None:
        _logger.info(message)

    @staticmethod
    def error(message: str) -> None:
        _logger.error(message)
