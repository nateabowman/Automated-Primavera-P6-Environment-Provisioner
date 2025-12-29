"""
Alerting System - Email, Slack, PagerDuty integrations
"""
import logging
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class AlertManager:
    """Manages alert notifications"""
    
    def __init__(self, config=None):
        self.config = config or {}
        self.email_config = self.config.get('alerts', {}).get('email', {})
        self.slack_config = self.config.get('alerts', {}).get('slack', {})
        self.pagerduty_config = self.config.get('alerts', {}).get('pagerduty', {})
    
    def send_email(self, to: str, subject: str, body: str, html_body: Optional[str] = None):
        """Send email alert"""
        if not self.email_config.get('enabled', False):
            return
        
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.email_config.get('from')
            msg['To'] = to
            
            msg.attach(MIMEText(body, 'plain'))
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))
            
            with smtplib.SMTP(self.email_config.get('smtp_host'), self.email_config.get('smtp_port', 587)) as server:
                server.starttls()
                if self.email_config.get('smtp_user'):
                    server.login(self.email_config.get('smtp_user'), self.email_config.get('smtp_password'))
                server.send_message(msg)
            
            logger.info(f"Email alert sent to {to}")
        except Exception as e:
            logger.error(f"Failed to send email alert: {str(e)}")
    
    def send_slack(self, message: str, channel: Optional[str] = None):
        """Send Slack alert"""
        if not self.slack_config.get('enabled', False):
            return
        
        try:
            webhook_url = self.slack_config.get('webhook_url')
            if not webhook_url:
                return
            
            payload = {
                'text': message,
                'channel': channel or self.slack_config.get('channel', '#alerts')
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info("Slack alert sent")
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {str(e)}")
    
    def send_pagerduty(self, summary: str, severity: str = 'error', details: Optional[Dict] = None):
        """Send PagerDuty alert"""
        if not self.pagerduty_config.get('enabled', False):
            return
        
        try:
            integration_key = self.pagerduty_config.get('integration_key')
            if not integration_key:
                return
            
            payload = {
                'routing_key': integration_key,
                'event_action': 'trigger',
                'payload': {
                    'summary': summary,
                    'severity': severity,
                    'source': 'P6 Provisioner',
                    'custom_details': details or {}
                }
            }
            
            response = requests.post(
                'https://events.pagerduty.com/v2/enqueue',
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            logger.info("PagerDuty alert sent")
        except Exception as e:
            logger.error(f"Failed to send PagerDuty alert: {str(e)}")
    
    def alert_task_failure(self, task_id: int, task_type: str, error: str):
        """Alert on task failure"""
        message = f"Task {task_id} ({task_type}) failed: {error}"
        
        # Send to all configured channels
        self.send_slack(f"🚨 {message}")
        self.send_pagerduty(message, severity='error', details={
            'task_id': task_id,
            'task_type': task_type,
            'error': error
        })
    
    def alert_api_error(self, endpoint: str, status_code: int, error: str):
        """Alert on API errors"""
        if status_code >= 500:
            message = f"API Error: {endpoint} returned {status_code}: {error}"
            self.send_slack(f"⚠️ {message}")
            self.send_pagerduty(message, severity='warning')


# Global alert manager instance
_alert_manager = None


def init_alerts(config):
    """Initialize alert manager"""
    global _alert_manager
    _alert_manager = AlertManager(config)


def get_alert_manager() -> AlertManager:
    """Get the global alert manager"""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager

