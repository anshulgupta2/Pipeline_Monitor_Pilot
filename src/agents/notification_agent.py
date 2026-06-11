"""Notification skill for incidents."""

from __future__ import annotations

import json
from typing import Any
from urllib import request

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("notification_agent")


class NotificationAgent:
    def notify_failure(self, payload: dict[str, Any]) -> None:
        logger.error("INCIDENT: %s", json.dumps(payload, default=str))
        webhook = settings.notify.WEBHOOK_URL
        if not webhook:
            return
        data = json.dumps(payload, default=str).encode("utf-8")
        req = request.Request(
            webhook,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=10) as resp:
                logger.info("Notification webhook status: %s", resp.status)
        except Exception as e:
            logger.warning("Notification webhook failed: %s", e)
