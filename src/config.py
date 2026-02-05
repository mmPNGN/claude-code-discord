"""設定管理モジュール"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv


@dataclass
class Config:
    """アプリケーション設定"""

    # Discord設定
    discord_token: str = ""
    allowed_user_ids: list[int] = field(default_factory=list)
    allowed_channel_ids: list[int] = field(default_factory=list)

    # Claude Code設定
    working_directory: str = ""
    claude_timeout: int = 300  # 秒
    skip_permissions: bool = False  # 権限確認をスキップするか

    # Bot設定
    bot_prefix: str | None = None  # Noneの場合はメンションのみ

    @classmethod
    def from_env(cls) -> "Config":
        """環境変数から設定を読み込む"""
        load_dotenv()

        # Discord Token
        discord_token = os.getenv("DISCORD_BOT_TOKEN", "")
        if not discord_token:
            raise ValueError("DISCORD_BOT_TOKEN is required")

        # 許可されたユーザーID
        allowed_ids_str = os.getenv("ALLOWED_USER_IDS", "")
        allowed_user_ids = []
        if allowed_ids_str:
            allowed_user_ids = [
                int(uid.strip())
                for uid in allowed_ids_str.split(",")
                if uid.strip()
            ]

        # 許可されたチャンネルID
        allowed_channels_str = os.getenv("ALLOWED_CHANNEL_IDS", "")
        allowed_channel_ids = []
        if allowed_channels_str:
            allowed_channel_ids = [
                int(cid.strip())
                for cid in allowed_channels_str.split(",")
                if cid.strip()
            ]

        # 作業ディレクトリ
        working_directory = os.getenv("WORKING_DIRECTORY", os.getcwd())

        # Claude Codeタイムアウト
        claude_timeout = int(os.getenv("CLAUDE_TIMEOUT", "300"))

        # 権限確認スキップ
        skip_permissions = os.getenv("SKIP_PERMISSIONS", "").lower() in ("true", "1", "yes")

        # Botプレフィックス
        bot_prefix = os.getenv("BOT_PREFIX", None)
        if bot_prefix == "":
            bot_prefix = None

        return cls(
            discord_token=discord_token,
            allowed_user_ids=allowed_user_ids,
            allowed_channel_ids=allowed_channel_ids,
            working_directory=working_directory,
            claude_timeout=claude_timeout,
            skip_permissions=skip_permissions,
            bot_prefix=bot_prefix,
        )

    def is_user_allowed(self, user_id: int) -> bool:
        """ユーザーが許可されているか確認"""
        # 許可リストが空の場合は全員許可
        if not self.allowed_user_ids:
            return True
        return user_id in self.allowed_user_ids

    def is_channel_allowed(self, channel_id: int) -> bool:
        """チャンネルが許可されているか確認"""
        # 許可リストが空の場合は全チャンネル許可
        if not self.allowed_channel_ids:
            return True
        return channel_id in self.allowed_channel_ids


# グローバル設定インスタンス
_config: Config | None = None


def get_config() -> Config:
    """設定を取得（シングルトン）"""
    global _config
    if _config is None:
        _config = Config.from_env()
    return _config
