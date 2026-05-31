"""Alerting service for notifications."""
import asyncio
import hashlib
import hmac
import json
import logging
from datetime import datetime
from typing import Optional

import httpx
import telegram
from telegram.constants import ParseMode

from ..models.alerts import Alert, WebhookConfig, WebhookPayload, AlertSeverity
from ..config import settings

logger = logging.getLogger(__name__)


class AlertingService:
    """Service for sending alert notifications via multiple channels."""

    def __init__(self):
        """Initialize alerting service."""
        self.config = settings.alerting
        self._webhooks: dict[str, WebhookConfig] = {}
        self._telegram_bot: Optional[telegram.Bot] = None
        self._telegram_enabled = False
        self._slack_enabled = False

        # Initialize enabled channels
        self._init_telegram()
        self._init_slack()

    def _init_telegram(self) -> None:
        """Initialize Telegram bot if configured."""
        telegram_config = self.config.telegram
        if telegram_config.enabled and telegram_config.bot_token:
            try:
                self._telegram_bot = telegram.Bot(token=telegram_config.bot_token)
                self._telegram_enabled = True
                logger.info("Telegram alerting enabled")
            except Exception as e:
                logger.error(f"Failed to initialize Telegram bot: {e}")
                self._telegram_enabled = False

    def _init_slack(self) -> None:
        """Check Slack configuration."""
        slack_config = self.config.slack
        if slack_config.enabled and slack_config.webhook_url:
            self._slack_enabled = True
            logger.info("Slack alerting enabled")
        else:
            self._slack_enabled = False

    def add_webhook(self, webhook: WebhookConfig) -> None:
        """Add a webhook configuration.

        Args:
            webhook: Webhook configuration
        """
        self._webhooks[webhook.webhook_id] = webhook
        logger.info(f"Added webhook: {webhook.name} ({webhook.webhook_id})")

    def remove_webhook(self, webhook_id: str) -> bool:
        """Remove a webhook configuration.

        Args:
            webhook_id: Webhook ID

        Returns:
            True if removed, False if not found
        """
        if webhook_id in self._webhooks:
            del self._webhooks[webhook_id]
            logger.info(f"Removed webhook: {webhook_id}")
            return True
        return False

    def get_webhooks(self) -> list[WebhookConfig]:
        """Get all configured webhooks.

        Returns:
            List of webhook configurations
        """
        return list(self._webhooks.values())

    def get_webhook(self, webhook_id: str) -> Optional[WebhookConfig]:
        """Get a webhook by ID.

        Args:
            webhook_id: Webhook ID

        Returns:
            Webhook configuration or None
        """
        return self._webhooks.get(webhook_id)

    async def send_alert(self, alert: Alert) -> dict[str, bool]:
        """Send alert to all enabled channels.

        Args:
            alert: Alert to send

        Returns:
            Dictionary with channel names and success status
        """
        results = {}

        # Send to Telegram
        if self._telegram_enabled:
            results["telegram"] = await self._send_telegram(alert)

        # Send to Slack
        if self._slack_enabled:
            results["slack"] = await self._send_slack(alert)

        # Send to custom webhooks
        for webhook_id, webhook in self._webhooks.items():
            if webhook.enabled:
                results[f"webhook_{webhook_id}"] = await self._send_webhook(webhook, alert)

        return results

    def send_alert_sync(self, alert: Alert) -> dict[str, bool]:
        """Synchronous version of send_alert.

        Args:
            alert: Alert to send

        Returns:
            Dictionary with channel names and success status
        """
        results = {}

        # Send to Telegram
        if self._telegram_enabled:
            results["telegram"] = self._send_telegram_sync(alert)

        # Send to Slack
        if self._slack_enabled:
            results["slack"] = self._send_slack_sync(alert)

        # Send to custom webhooks
        for webhook_id, webhook in self._webhooks.items():
            if webhook.enabled:
                results[f"webhook_{webhook_id}"] = self._send_webhook_sync(webhook, alert)

        return results

    async def _send_telegram(self, alert: Alert) -> bool:
        """Send alert to Telegram.

        Args:
            alert: Alert to send

        Returns:
            True if successful
        """
        if not self._telegram_bot:
            return False

        telegram_config = self.config.telegram

        # Format message
        emoji = self._get_severity_emoji(alert.severity)
        message = self._format_telegram_message(alert, emoji)

        try:
            await self._telegram_bot.send_message(
                chat_id=telegram_config.chat_id or "",
                text=message,
                parse_mode=ParseMode.HTML,
            )
            logger.info(f"Sent Telegram alert: {alert.alert_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False

    def _send_telegram_sync(self, alert: Alert) -> bool:
        """Synchronous version of _send_telegram."""
        if not self._telegram_bot:
            return False

        telegram_config = self.config.telegram
        emoji = self._get_severity_emoji(alert.severity)
        message = self._format_telegram_message(alert, emoji)

        try:
            # Create new bot instance for sync call
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(
                    self._telegram_bot.send_message(
                        chat_id=telegram_config.chat_id or "",
                        text=message,
                        parse_mode=ParseMode.HTML,
                    )
                )
            finally:
                loop.close()
            return True
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False

    def _format_telegram_message(self, alert: Alert, emoji: str) -> str:
        """Format alert as Telegram message.

        Args:
            alert: Alert to format
            emoji: Severity emoji

        Returns:
            Formatted message
        """
        lines = [
            f"{emoji} <b>UEBA Alert</b>",
            f"<b>Severity:</b> {alert.severity.value.upper()}",
            f"<b>User:</b> {alert.user_id}",
            f"<b>Type:</b> {alert.anomaly_type.value}",
            f"<b>Risk Score:</b> {alert.risk_score:.2f}",
            "",
            f"<b>Description:</b>",
            alert.description,
        ]

        if alert.details.get("ip_address"):
            lines.append(f"<b>IP:</b> {alert.details['ip_address']}")

        if alert.details.get("location"):
            loc = alert.details["location"]
            city = loc.get("city", "Unknown")
            country = loc.get("country", "Unknown")
            lines.append(f"<b>Location:</b> {city}, {country}")

        lines.extend([
            "",
            f"<code>Alert ID: {alert.alert_id}</code>",
        ])

        return "\n".join(lines)

    async def _send_slack(self, alert: Alert) -> bool:
        """Send alert to Slack webhook.

        Args:
            alert: Alert to send

        Returns:
            True if successful
        """
        webhook_url = self.config.slack.webhook_url
        if not webhook_url:
            return False

        color = self._get_severity_color(alert.severity)
        payload = {
            "attachments": [
                {
                    "color": color,
                    "blocks": [
                        {
                            "type": "header",
                            "text": {
                                "type": "plain_text",
                                "text": f"UEBA Alert: {alert.severity.value.upper()}",
                                "emoji": True,
                            }
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*User:*\n{alert.user_id}"},
                                {"type": "mrkdwn", "text": f"*Type:*\n{alert.anomaly_type.value}"},
                                {"type": "mrkdwn", "text": f"*Risk Score:*\n{alert.risk_score:.2f}"},
                                {"type": "mrkdwn", "text": f"*Time:*\n{alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"},
                            ]
                        },
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"*Description:*\n{alert.description}"
                            }
                        }
                    ]
                }
            ]
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook_url,
                    json=payload,
                    timeout=10.0,
                )
                if response.status_code == 200:
                    logger.info(f"Sent Slack alert: {alert.alert_id}")
                    return True
                else:
                    logger.error(f"Slack webhook returned {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send Slack message: {e}")
            return False

    def _send_slack_sync(self, alert: Alert) -> bool:
        """Synchronous version of _send_slack."""
        webhook_url = self.config.slack.webhook_url
        if not webhook_url:
            return False

        color = self._get_severity_color(alert.severity)
        payload = {
            "attachments": [
                {
                    "color": color,
                    "blocks": [
                        {
                            "type": "header",
                            "text": {
                                "type": "plain_text",
                                "text": f"UEBA Alert: {alert.severity.value.upper()}",
                                "emoji": True,
                            }
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*User:*\n{alert.user_id}"},
                                {"type": "mrkdwn", "text": f"*Type:*\n{alert.anomaly_type.value}"},
                                {"type": "mrkdwn", "text": f"*Risk Score:*\n{alert.risk_score:.2f}"},
                                {"type": "mrkdwn", "text": f"*Time:*\n{alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"},
                            ]
                        },
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"*Description:*\n{alert.description}"
                            }
                        }
                    ]
                }
            ]
        }

        try:
            response = httpx.post(webhook_url, json=payload, timeout=10.0)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to send Slack message: {e}")
            return False

    async def _send_webhook(self, webhook: WebhookConfig, alert: Alert) -> bool:
        """Send alert to custom webhook.

        Args:
            webhook: Webhook configuration
            alert: Alert to send

        Returns:
            True if successful
        """
        payload = WebhookPayload(
            event="anomaly_detected",
            timestamp=datetime.utcnow(),
            data=alert.model_dump(mode="json"),
        )

        headers = {"Content-Type": "application/json"}
        headers.update(webhook.headers)

        # Add signature if secret is configured
        if webhook.secret:
            signature = self._generate_signature(payload.model_dump_json(), webhook.secret)
            headers["X-Signature"] = signature

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook.url,
                    content=payload.model_dump_json(),
                    headers=headers,
                    timeout=10.0,
                )
                if response.status_code in (200, 201, 202, 204):
                    logger.info(f"Sent webhook alert to {webhook.name}: {alert.alert_id}")
                    return True
                else:
                    logger.error(f"Webhook {webhook.name} returned {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send webhook to {webhook.name}: {e}")
            return False

    def _send_webhook_sync(self, webhook: WebhookConfig, alert: Alert) -> bool:
        """Synchronous version of _send_webhook."""
        payload = WebhookPayload(
            event="anomaly_detected",
            timestamp=datetime.utcnow(),
            data=alert.model_dump(mode="json"),
        )

        headers = {"Content-Type": "application/json"}
        headers.update(webhook.headers)

        if webhook.secret:
            signature = self._generate_signature(payload.model_dump_json(), webhook.secret)
            headers["X-Signature"] = signature

        try:
            response = httpx.post(
                webhook.url,
                content=payload.model_dump_json(),
                headers=headers,
                timeout=10.0,
            )
            return response.status_code in (200, 201, 202, 204)
        except Exception as e:
            logger.error(f"Failed to send webhook to {webhook.name}: {e}")
            return False

    def _generate_signature(self, payload: str, secret: str) -> str:
        """Generate HMAC signature for webhook payload.

        Args:
            payload: JSON payload string
            secret: Secret key

        Returns:
            HMAC-SHA256 signature
        """
        return hmac.new(
            secret.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()

    def _get_severity_emoji(self, severity: AlertSeverity) -> str:
        """Get emoji for severity level."""
        return {
            AlertSeverity.LOW: "\U0001F7E2",       # Green circle
            AlertSeverity.MEDIUM: "\U0001F7E1",    # Yellow circle
            AlertSeverity.HIGH: "\U0001F7E0",      # Orange circle
            AlertSeverity.CRITICAL: "\U0001F534",  # Red circle
        }.get(severity, "\U0001F7E2")

    def _get_severity_color(self, severity: AlertSeverity) -> str:
        """Get Slack color for severity level."""
        return {
            AlertSeverity.LOW: "#36a64f",          # Green
            AlertSeverity.MEDIUM: "#ffcc00",       # Yellow
            AlertSeverity.HIGH: "#ff9900",         # Orange
            AlertSeverity.CRITICAL: "#ff0000",     # Red
        }.get(severity, "#36a64f")
