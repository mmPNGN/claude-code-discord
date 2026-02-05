"""Claude Code Discord Bot エントリーポイント"""

import logging
import sys

from src.bot import create_bot
from src.config import get_config


def setup_logging() -> None:
    """ロギングの設定"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )

    # discord.pyのログレベルを調整
    logging.getLogger("discord").setLevel(logging.WARNING)
    logging.getLogger("discord.http").setLevel(logging.WARNING)


def main() -> None:
    """メインエントリーポイント"""
    setup_logging()
    logger = logging.getLogger(__name__)

    try:
        # 設定を読み込み
        config = get_config()
        logger.info("Configuration loaded successfully")

        # Botを作成
        bot = create_bot(config)

        # Botを起動
        logger.info("Starting bot...")
        bot.run(config.discord_token)

    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
