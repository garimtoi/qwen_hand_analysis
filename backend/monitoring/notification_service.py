"""
Notification Service - 알림 발송 서비스 (Slack, Email 등)
"""

import requests
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from datetime import datetime, timezone


class NotificationChannel(ABC):
    """알림 채널 추상 클래스"""

    @abstractmethod
    def send(self, event: str, message: str, **metadata):
        """
        알림 발송

        Args:
            event: 이벤트 타입 (예: "ANALYSIS_COMPLETE")
            message: 메시지 내용
            **metadata: 추가 메타데이터
        """
        pass


class SlackChannel(NotificationChannel):
    """Slack 웹훅 채널"""

    def __init__(self, webhook_url: str):
        """
        초기화

        Args:
            webhook_url: Slack incoming webhook URL
        """
        if not webhook_url:
            raise ValueError("Slack webhook URL is required")

        self.webhook_url = webhook_url

    def send(self, event: str, message: str, **metadata):
        """
        Slack으로 알림 발송

        Args:
            event: 이벤트 타입
            message: 메시지
            **metadata: 메타데이터 (job_id, hands_count 등)
        """
        # 이벤트별 이모지 (Slack에만 사용)
        event_emoji = {
            "START": ":rocket:",
            "PROGRESS": ":hourglass_flowing_sand:",
            "CHECKPOINT": ":floppy_disk:",
            "COMPLETE": ":white_check_mark:",
            "ERROR": ":x:",
            "RETRY": ":arrows_counterclockwise:"
        }

        emoji = event_emoji.get(event, ":information_source:")

        # Slack 블록 포맷
        payload = {
            "text": f"{emoji} [{event}] {message}",
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{emoji} *{event}*\n{message}"
                    }
                }
            ]
        }

        # 메타데이터 추가
        if metadata:
            context_elements = []

            for key, value in metadata.items():
                # 특정 키는 강조
                if key in ["job_id", "hands_count", "error"]:
                    context_elements.append({
                        "type": "mrkdwn",
                        "text": f"*{key}*: `{value}`"
                    })
                else:
                    context_elements.append({
                        "type": "mrkdwn",
                        "text": f"{key}: {value}"
                    })

            if context_elements:
                payload["blocks"].append({
                    "type": "context",
                    "elements": context_elements
                })

        # 타임스탬프 추가
        payload["blocks"].append({
            "type": "context",
            "elements": [{
                "type": "mrkdwn",
                "text": f":clock1: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
            }]
        })

        # HTTP POST 요청
        try:
            response = requests.post(
                self.webhook_url,
                data=json.dumps(payload),
                headers={'Content-Type': 'application/json'},
                timeout=10
            )

            if response.status_code != 200:
                print(f"[SLACK] Error: {response.status_code} - {response.text}")

        except Exception as e:
            print(f"[SLACK] Failed to send notification: {e}")


class EmailChannel(NotificationChannel):
    """이메일 채널 (예시 - SendGrid, AWS SES 등으로 확장 가능)"""

    def __init__(self, smtp_config: Dict[str, Any] = None):
        """
        초기화

        Args:
            smtp_config: SMTP 설정 (host, port, username, password 등)
        """
        self.smtp_config = smtp_config or {}

    def send(self, event: str, message: str, **metadata):
        """
        이메일 발송 (구현 예시)

        Args:
            event: 이벤트
            message: 메시지
            **metadata: 메타데이터
        """
        # TODO: SMTP 또는 SendGrid, AWS SES를 사용한 이메일 발송 구현
        print(f"[EMAIL] {event}: {message}")
        print(f"        Metadata: {metadata}")


class ConsoleChannel(NotificationChannel):
    """콘솔 출력 채널 (개발용)"""

    def send(self, event: str, message: str, **metadata):
        """
        콘솔에 출력 (Windows 인코딩 호환)

        Args:
            event: 이벤트
            message: 메시지
            **metadata: 메타데이터
        """
        timestamp = datetime.now().strftime('%H:%M:%S')

        # 안전한 print (이모지 제거)
        safe_message = message.encode('ascii', errors='ignore').decode('ascii') if message else ""

        print(f"\n[{timestamp}] [NOTIFICATION] {event}")
        print(f"  Message: {safe_message}")

        if metadata:
            print(f"  Metadata:")
            for key, value in metadata.items():
                safe_value = str(value).encode('ascii', errors='ignore').decode('ascii')
                print(f"    - {key}: {safe_value}")


class NotificationService:
    """알림 서비스 - 여러 채널로 알림 발송"""

    def __init__(self):
        """초기화"""
        self.channels: List[NotificationChannel] = []

    def add_channel(self, channel: NotificationChannel):
        """
        알림 채널 추가

        Args:
            channel: NotificationChannel 인스턴스
        """
        if not isinstance(channel, NotificationChannel):
            raise TypeError(f"channel must be NotificationChannel, got {type(channel)}")

        self.channels.append(channel)
        print(f"[NOTIFY] Added channel: {channel.__class__.__name__}")

    def remove_channel(self, channel_class):
        """
        특정 타입의 채널 제거

        Args:
            channel_class: 채널 클래스 (예: SlackChannel)
        """
        self.channels = [
            ch for ch in self.channels
            if not isinstance(ch, channel_class)
        ]

    def notify(self, event: str, message: str, **metadata):
        """
        모든 채널에 알림 발송

        Args:
            event: 이벤트 타입
            message: 메시지
            **metadata: 메타데이터
        """
        if not self.channels:
            print(f"[NOTIFY] Warning: No channels configured")
            return

        for channel in self.channels:
            try:
                channel.send(event, message, **metadata)
            except Exception as e:
                print(f"[NOTIFY] Error in {channel.__class__.__name__}: {e}")


# 싱글톤 인스턴스
_global_notification_service: NotificationService = None


def get_notification_service() -> NotificationService:
    """
    전역 NotificationService 인스턴스 반환

    Returns:
        NotificationService 싱글톤 인스턴스
    """
    global _global_notification_service

    if _global_notification_service is None:
        _global_notification_service = NotificationService()

    return _global_notification_service
