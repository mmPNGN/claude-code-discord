"""Claude Code実行モジュール"""

import asyncio
import json
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class PermissionAction(Enum):
    """権限確認への応答"""
    YES = "yes"
    YES_ALL = "yes_all"
    NO = "no"


@dataclass
class ClaudeResponse:
    """Claude Codeの応答"""
    content: str
    session_id: str | None = None
    is_error: bool = False
    cost_usd: float | None = None


class ClaudeRunner:
    """Claude Code CLIを実行するクラス"""

    def __init__(
        self,
        working_directory: str,
        timeout: int = 300,
    ):
        self.working_directory = working_directory
        self.timeout = timeout

    async def run(
        self,
        prompt: str,
        session_id: str | None = None,
        skip_permissions: bool = False,
    ) -> ClaudeResponse:
        """
        Claude Codeを実行してレスポンスを取得
        """
        cmd = self._build_command(prompt, session_id, skip_permissions)

        logger.info(f"Running Claude Code: {' '.join(cmd)}")

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_directory,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout,
            )

            stdout_text = stdout.decode("utf-8", errors="replace")
            stderr_text = stderr.decode("utf-8", errors="replace")

            logger.debug(f"stdout: {stdout_text[:500]}")
            logger.debug(f"stderr: {stderr_text[:500]}")

            if process.returncode != 0:
                logger.error(f"Claude Code error (exit {process.returncode}): {stderr_text}")
                return ClaudeResponse(
                    content=f"エラーが発生しました:\n{stderr_text or stdout_text}",
                    is_error=True,
                )

            return self._parse_output(stdout_text)

        except asyncio.TimeoutError:
            logger.error(f"Claude Code timed out after {self.timeout}s")
            try:
                process.kill()
                await process.wait()
            except Exception:
                pass
            return ClaudeResponse(
                content=f"タイムアウトしました（{self.timeout}秒）",
                is_error=True,
            )
        except Exception as e:
            logger.exception("Failed to run Claude Code")
            return ClaudeResponse(
                content=f"実行エラー: {str(e)}",
                is_error=True,
            )

    def _build_command(
        self,
        prompt: str,
        session_id: str | None,
        skip_permissions: bool,
    ) -> list[str]:
        """実行コマンドを構築"""
        cmd = [
            "claude",
            "--print",
            "--output-format", "json",
        ]

        if skip_permissions:
            cmd.append("--dangerously-skip-permissions")

        if session_id:
            cmd.extend(["--resume", session_id])

        cmd.extend(["--", prompt])

        return cmd

    def _parse_output(self, output: str) -> ClaudeResponse:
        """JSON出力をパース"""
        try:
            data = json.loads(output)

            content = ""
            session_id = data.get("session_id")
            cost_usd = data.get("cost_usd")

            result = data.get("result", "")
            if isinstance(result, str):
                content = result
            elif isinstance(result, list):
                text_parts = []
                for block in result:
                    if isinstance(block, dict):
                        if block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                    elif isinstance(block, str):
                        text_parts.append(block)
                content = "\n".join(text_parts)

            if not content:
                content = "(空の応答)"

            return ClaudeResponse(
                content=content,
                session_id=session_id,
                cost_usd=cost_usd,
            )

        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON, returning raw output")
            return ClaudeResponse(content=output.strip() or "(空の応答)")
