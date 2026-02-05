"""Discord Botモジュール"""

import logging
import re

import discord
from discord.ext import commands
from discord import ui

from .config import Config
from .formatter import format_response
from .session import SessionManager, PermissionMode

logger = logging.getLogger(__name__)

# 権限確認を検出するパターン
PERMISSION_REQUEST_PATTERNS = [
    r"権限が必要",
    r"許可をいただければ",
    r"許可が必要",
    r"書き込み権限",
    r"編集権限",
    r"実行権限",
    r"permission",
    r"Do you want to",
    r"Would you like to",
    r"approve",
]


class PermissionView(ui.View):
    """権限確認のボタンUI"""

    def __init__(self, user_id: int, timeout: float = 60.0):
        super().__init__(timeout=timeout)
        self.user_id = user_id
        self.value: str | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """操作者が元のユーザーか確認"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "この操作は実行できません。",
                ephemeral=True,
            )
            return False
        return True

    @ui.button(label="Yes（今回のみ）", style=discord.ButtonStyle.success)
    async def yes_button(self, interaction: discord.Interaction, button: ui.Button):
        self.value = "yes"
        await interaction.response.defer()
        self.stop()

    @ui.button(label="Yes, all（このセッション）", style=discord.ButtonStyle.primary)
    async def yes_all_button(self, interaction: discord.Interaction, button: ui.Button):
        self.value = "yes_all"
        await interaction.response.defer()
        self.stop()

    @ui.button(label="No", style=discord.ButtonStyle.danger)
    async def no_button(self, interaction: discord.Interaction, button: ui.Button):
        self.value = "no"
        await interaction.response.defer()
        self.stop()


class PermissionModeView(ui.View):
    """権限モード設定のUI"""

    def __init__(self, user_id: int, timeout: float = 60.0):
        super().__init__(timeout=timeout)
        self.user_id = user_id
        self.value: PermissionMode | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "この操作は実行できません。",
                ephemeral=True,
            )
            return False
        return True

    @ui.button(label="毎回確認", style=discord.ButtonStyle.secondary)
    async def ask_button(self, interaction: discord.Interaction, button: ui.Button):
        self.value = PermissionMode.ASK
        await interaction.response.defer()
        self.stop()

    @ui.button(label="全て許可", style=discord.ButtonStyle.success)
    async def allow_button(self, interaction: discord.Interaction, button: ui.Button):
        self.value = PermissionMode.ALLOW_SESSION
        await interaction.response.defer()
        self.stop()

    @ui.button(label="全て拒否", style=discord.ButtonStyle.danger)
    async def deny_button(self, interaction: discord.Interaction, button: ui.Button):
        self.value = PermissionMode.DENY_SESSION
        await interaction.response.defer()
        self.stop()


def is_permission_request(content: str) -> bool:
    """権限確認のリクエストかどうかを判定"""
    for pattern in PERMISSION_REQUEST_PATTERNS:
        if re.search(pattern, content, re.IGNORECASE):
            return True
    return False


class ClaudeCodeBot(commands.Bot):
    """Claude Code Discord Bot"""

    def __init__(self, config: Config):
        # Intentsの設定
        intents = discord.Intents.default()
        intents.message_content = True

        # プレフィックスの設定
        prefix = config.bot_prefix if config.bot_prefix else "!"
        super().__init__(command_prefix=prefix, intents=intents)

        self.config = config
        self.session_manager = SessionManager(config)

        # プレフィックスがない場合はメンションのみで反応
        self.use_prefix = config.bot_prefix is not None

    async def setup_hook(self) -> None:
        """Botの初期化"""
        logger.info("Bot is setting up...")

    async def on_ready(self) -> None:
        """Bot起動時のイベント"""
        logger.info(f"Logged in as {self.user} (ID: {self.user.id})")
        logger.info(f"Working directory: {self.config.working_directory}")

        if self.config.allowed_user_ids:
            logger.info(f"Allowed users: {self.config.allowed_user_ids}")
        else:
            logger.warning("No user restrictions - anyone can use this bot")

        if self.config.allowed_channel_ids:
            logger.info(f"Allowed channels: {self.config.allowed_channel_ids}")
        else:
            logger.warning("No channel restrictions - bot responds in all channels")

    async def on_message(self, message: discord.Message) -> None:
        """メッセージ受信時のイベント"""
        # 自分自身のメッセージは無視
        if message.author == self.user:
            return

        # Botのメッセージは無視
        if message.author.bot:
            return

        # チャンネルチェック
        if not self.config.is_channel_allowed(message.channel.id):
            return

        # 権限チェック
        if not self.config.is_user_allowed(message.author.id):
            logger.debug(f"Ignoring message from unauthorized user: {message.author.id}")
            return

        # メッセージの内容を取得
        content = message.content.strip()

        # プレフィックスまたはメンションで始まるか確認
        should_respond = False
        prompt = content

        # メンションで始まる場合
        if self.user.mentioned_in(message) and not message.mention_everyone:
            # メンションを除去
            prompt = content.replace(f"<@{self.user.id}>", "").strip()
            prompt = prompt.replace(f"<@!{self.user.id}>", "").strip()
            should_respond = True

        # プレフィックスで始まる場合
        elif self.use_prefix and content.startswith(self.config.bot_prefix):
            prompt = content[len(self.config.bot_prefix):].strip()
            should_respond = True

        # プレフィックスなしの場合は全メッセージに反応
        elif not self.use_prefix:
            should_respond = True

        if not should_respond:
            return

        # 空のプロンプトは無視
        if not prompt:
            return

        # 特殊コマンドの処理
        prompt_lower = prompt.lower()

        if prompt_lower in ["reset", "/reset", "リセット"]:
            await self._handle_reset(message)
            return

        if prompt_lower in ["status", "/status", "ステータス"]:
            await self._handle_status(message)
            return

        if prompt_lower in ["permission", "/permission", "権限", "権限設定"]:
            await self._handle_permission_settings(message)
            return

        if prompt_lower in ["allow_all", "/allow_all", "全許可"]:
            await self._handle_quick_allow(message)
            return

        if prompt_lower in ["deny_all", "/deny_all", "全拒否"]:
            await self._handle_quick_deny(message)
            return

        # Claude Codeを実行
        await self._handle_claude_message(message, prompt)

    async def _handle_claude_message(
        self,
        message: discord.Message,
        prompt: str,
        force_skip: bool | None = None,
    ) -> None:
        """Claude Codeにメッセージを送信"""
        # typing表示を開始
        async with message.channel.typing():
            try:
                # Claude Codeを実行
                response = await self.session_manager.send_message(
                    channel_id=message.channel.id,
                    message=prompt,
                    force_skip_permissions=force_skip,
                )

                # 権限確認の検出（エラーでなくても検出）
                if is_permission_request(response.content):
                    await self._handle_permission_request(message, prompt, response.content)
                    return

                # レスポンスをフォーマット
                formatted_messages = format_response(response.content)

                # メッセージを送信
                for msg in formatted_messages:
                    await message.channel.send(msg)

            except Exception as e:
                logger.exception("Error handling message")
                await message.channel.send(f"エラーが発生しました: {str(e)}")

    async def _handle_permission_request(
        self,
        message: discord.Message,
        original_prompt: str,
        error_content: str,
    ) -> None:
        """権限確認を処理"""
        # エラー内容を表示
        truncated_error = error_content[:500] + "..." if len(error_content) > 500 else error_content

        view = PermissionView(user_id=message.author.id)
        permission_msg = await message.channel.send(
            f"**権限の確認が必要です:**\n```\n{truncated_error}\n```\n"
            "この操作を許可しますか？",
            view=view,
        )

        # ユーザーの選択を待機
        await view.wait()

        # ボタンを無効化
        for item in view.children:
            item.disabled = True
        await permission_msg.edit(view=view)

        if view.value == "yes":
            # 今回のみ許可して再実行
            await message.channel.send("許可しました。再実行します...")
            await self._handle_claude_message(message, original_prompt, force_skip=True)

        elif view.value == "yes_all":
            # このセッションで全て許可
            self.session_manager.set_permission_mode(
                message.channel.id,
                PermissionMode.ALLOW_SESSION,
            )
            await message.channel.send("このセッションで全ての操作を許可しました。再実行します...")
            await self._handle_claude_message(message, original_prompt, force_skip=True)

        elif view.value == "no":
            await message.channel.send("操作を拒否しました。")

        else:
            # タイムアウト
            await message.channel.send("タイムアウトしました。操作はキャンセルされました。")

    async def _handle_reset(self, message: discord.Message) -> None:
        """セッションをリセット"""
        self.session_manager.reset_session(message.channel.id)
        await message.channel.send("セッションをリセットしました。")

    async def _handle_status(self, message: discord.Message) -> None:
        """セッション情報を表示"""
        info = self.session_manager.get_session_info(message.channel.id)
        await message.channel.send(f"```\n{info}\n```")

    async def _handle_permission_settings(self, message: discord.Message) -> None:
        """権限設定のUIを表示"""
        session = self.session_manager.get_session(message.channel.id)

        mode_display = {
            PermissionMode.ASK: "毎回確認",
            PermissionMode.ALLOW_SESSION: "全て許可",
            PermissionMode.DENY_SESSION: "全て拒否",
        }
        current = mode_display[session.permission_mode]

        view = PermissionModeView(user_id=message.author.id)
        settings_msg = await message.channel.send(
            f"**権限設定**\n現在のモード: **{current}**\n\n新しいモードを選択してください:",
            view=view,
        )

        await view.wait()

        # ボタンを無効化
        for item in view.children:
            item.disabled = True
        await settings_msg.edit(view=view)

        if view.value:
            self.session_manager.set_permission_mode(message.channel.id, view.value)
            new_mode = mode_display[view.value]
            await message.channel.send(f"権限モードを **{new_mode}** に変更しました。")
        else:
            await message.channel.send("タイムアウトしました。")

    async def _handle_quick_allow(self, message: discord.Message) -> None:
        """クイック許可コマンド"""
        self.session_manager.set_permission_mode(
            message.channel.id,
            PermissionMode.ALLOW_SESSION,
        )
        await message.channel.send("このセッションで全ての操作を許可しました。")

    async def _handle_quick_deny(self, message: discord.Message) -> None:
        """クイック拒否コマンド"""
        self.session_manager.set_permission_mode(
            message.channel.id,
            PermissionMode.DENY_SESSION,
        )
        await message.channel.send("このセッションで全ての操作を拒否しました。")


def create_bot(config: Config) -> ClaudeCodeBot:
    """Botインスタンスを作成"""
    return ClaudeCodeBot(config)
