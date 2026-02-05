"""出力整形モジュール"""

import re

# Discordのメッセージ上限
DISCORD_MAX_LENGTH = 2000

# コードブロック用の予約文字数
CODE_BLOCK_OVERHEAD = 10  # ```\n...\n```


def remove_ansi_codes(text: str) -> str:
    """ANSIエスケープコードを除去"""
    ansi_pattern = re.compile(r"\x1b\[[0-9;]*m")
    return ansi_pattern.sub("", text)


def split_message(
    text: str,
    max_length: int = DISCORD_MAX_LENGTH,
) -> list[str]:
    """
    長いメッセージを分割

    コードブロックの途中で切れないように考慮する

    Args:
        text: 分割するテキスト
        max_length: 最大長（デフォルト: 2000）

    Returns:
        分割されたメッセージのリスト
    """
    if len(text) <= max_length:
        return [text]

    chunks = []
    remaining = text

    while remaining:
        if len(remaining) <= max_length:
            chunks.append(remaining)
            break

        # 分割位置を決定
        split_pos = _find_split_position(remaining, max_length)
        chunk = remaining[:split_pos]
        remaining = remaining[split_pos:]

        # コードブロックの整合性を確保
        chunk, remaining = _balance_code_blocks(chunk, remaining)

        chunks.append(chunk)

    return chunks


def _find_split_position(text: str, max_length: int) -> int:
    """適切な分割位置を見つける"""
    # 最大長以内で最後の改行を探す
    search_text = text[:max_length]

    # 優先順位: 空行 > 改行 > スペース > 強制分割
    # 空行で分割
    last_blank_line = search_text.rfind("\n\n")
    if last_blank_line > max_length // 2:
        return last_blank_line + 2

    # 改行で分割
    last_newline = search_text.rfind("\n")
    if last_newline > max_length // 2:
        return last_newline + 1

    # スペースで分割
    last_space = search_text.rfind(" ")
    if last_space > max_length // 2:
        return last_space + 1

    # 強制分割
    return max_length


def _balance_code_blocks(chunk: str, remaining: str) -> tuple[str, str]:
    """コードブロックの開閉を整える"""
    # コードブロックの数をカウント
    backticks_in_chunk = chunk.count("```")

    # 奇数個の場合、コードブロックが開いたまま
    if backticks_in_chunk % 2 == 1:
        # チャンクの末尾にコードブロックを閉じる
        chunk = chunk + "\n```"
        # 次のチャンクの先頭でコードブロックを開く
        remaining = "```\n" + remaining

    return chunk, remaining


def format_response(content: str) -> list[str]:
    """
    Claude Codeの応答をDiscord用にフォーマット

    Args:
        content: Claude Codeからの応答

    Returns:
        フォーマット済みメッセージのリスト（分割済み）
    """
    # ANSIコードを除去
    cleaned = remove_ansi_codes(content)

    # 前後の空白を除去
    cleaned = cleaned.strip()

    # 空の場合
    if not cleaned:
        return ["(応答なし)"]

    # メッセージを分割
    return split_message(cleaned)
