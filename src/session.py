"""セッション管理モジュール"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .claude_runner import ClaudeRunner, ClaudeResponse
from .config import Config

logger = logging.getLogger(__name__)


class PermissionMode(Enum):
    """セッションの権限モード"""
    ASK = "ask"  # 毎回確認（デフォルト）
    ALLOW_SESSION = "allow_session"  # このセッションで全て許可
    DENY_SESSION = "deny_session"  # このセッションで全て拒否


@dataclass
class Session:
    """チャンネルごとのセッション"""

    channel_id: int
    session_id: str | None = None  # Claude Codeのセッションid
    created_at: datetime = field(default_factory=datetime.now)
    last_active: datetime = field(default_factory=datetime.now)
    message_count: int = 0
    permission_mode: PermissionMode = PermissionMode.ASK

    def update_activity(self) -> None:
        """アクティビティを更新"""
        self.last_active = datetime.now()
        self.message_count += 1

    def set_permission_mode(self, mode: PermissionMode) -> None:
        """権限モードを設定"""
        self.permission_mode = mode
        logger.info(f"Channel {self.channel_id}: permission mode set to {mode.value}")

    @property
    def skip_permissions(self) -> bool:
        """権限確認をスキップするか"""
        return self.permission_mode == PermissionMode.ALLOW_SESSION


class SessionManager:
    """セッションを管理するクラス"""

    def __init__(self, config: Config):
        self.config = config
        self.sessions: dict[int, Session] = {}
        self.runner = ClaudeRunner(
            working_directory=config.working_directory,
            timeout=config.claude_timeout,
        )
        # グローバル設定の権限スキップ
        self._global_skip_permissions = config.skip_permissions

    def get_session(self, channel_id: int) -> Session:
        """セッションを取得（なければ作成）"""
        if channel_id not in self.sessions:
            # グローバル設定がtrueならセッションも許可モードで開始
            initial_mode = (
                PermissionMode.ALLOW_SESSION
                if self._global_skip_permissions
                else PermissionMode.ASK
            )
            self.sessions[channel_id] = Session(
                channel_id=channel_id,
                permission_mode=initial_mode,
            )
            logger.info(f"Created new session for channel {channel_id}")
        return self.sessions[channel_id]

    def reset_session(self, channel_id: int) -> None:
        """セッションをリセット"""
        if channel_id in self.sessions:
            del self.sessions[channel_id]
            logger.info(f"Reset session for channel {channel_id}")

    def set_permission_mode(self, channel_id: int, mode: PermissionMode) -> None:
        """セッションの権限モードを設定"""
        session = self.get_session(channel_id)
        session.set_permission_mode(mode)

    async def send_message(
        self,
        channel_id: int,
        message: str,
        force_skip_permissions: bool | None = None,
    ) -> ClaudeResponse:
        """
        メッセージを送信してレスポンスを取得

        Args:
            channel_id: DiscordチャンネルID
            message: ユーザーからのメッセージ
            force_skip_permissions: 権限スキップを強制（Noneならセッション設定に従う）

        Returns:
            ClaudeResponse: Claude Codeの応答
        """
        session = self.get_session(channel_id)
        session.update_activity()

        # 権限スキップの判定
        if force_skip_permissions is not None:
            skip = force_skip_permissions
        else:
            skip = session.skip_permissions

        # Claude Codeを実行
        response = await self.runner.run(
            prompt=message,
            session_id=session.session_id,
            skip_permissions=skip,
        )

        # セッションIDを更新
        if response.session_id:
            session.session_id = response.session_id
            logger.debug(f"Updated session_id: {session.session_id}")

        return response

    def get_session_info(self, channel_id: int) -> str:
        """セッション情報を取得"""
        if channel_id not in self.sessions:
            return "セッションなし"

        session = self.sessions[channel_id]

        permission_mode_display = {
            PermissionMode.ASK: "毎回確認",
            PermissionMode.ALLOW_SESSION: "全て許可",
            PermissionMode.DENY_SESSION: "全て拒否",
        }

        return (
            f"セッションID: {session.session_id or '(未設定)'}\n"
            f"メッセージ数: {session.message_count}\n"
            f"権限モード: {permission_mode_display[session.permission_mode]}\n"
            f"開始: {session.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"最終: {session.last_active.strftime('%Y-%m-%d %H:%M:%S')}"
        )
