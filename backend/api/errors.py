"""Turning pipeline failures into safe API errors.

The full exception (which can include Anthropic's error body and request id)
goes to the server log for debugging; the caller only sees a generic message.
"""

import logging

from fastapi import HTTPException

logger = logging.getLogger("lore.api")

UPSTREAM_MESSAGE = "Lore-IT couldn't get an answer right now. Please try again in a moment."


def upstream_failure(feature: str, exc: Exception) -> HTTPException:
    logger.exception("%s failed: %s", feature, exc)
    return HTTPException(status_code=502, detail=UPSTREAM_MESSAGE)
