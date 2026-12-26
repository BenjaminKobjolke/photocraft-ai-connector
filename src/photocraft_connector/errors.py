"""The one error type for expected failures; the command line turns it into a message and an exit code."""


class ConnectorError(Exception):
    """Something the caller can fix: bad input, a missing program, a failed PhotoCraft run."""
