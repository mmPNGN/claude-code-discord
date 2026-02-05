# Claude Code Discord Bot

DiscordからClaude Code CLIを操作できるBotです。特定のチャンネルでメッセージを送信すると、Claude Codeが応答します。

## 機能

- Discordメッセージ経由でClaude Codeを実行
- セッション継続（会話の文脈を維持）
- 特定チャンネル・特定ユーザーのみに制限可能
- 長文の自動分割（Discord 2000文字制限対応）

## 必要条件

- Python 3.11以上
- [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code) がインストール済みで認証済み
- Discord アカウント

## セットアップ

### 1. Discord Botの作成

#### 1.1 アプリケーション作成

1. [Discord Developer Portal](https://discord.com/developers/applications) にアクセス
2. 「**New Application**」をクリック
3. 名前を入力して「**Create**」

#### 1.2 Botの設定

1. 左メニューの「**Bot**」をクリック
2. 「**Reset Token**」をクリックしてトークンを取得（後で使用）
3. 下にスクロールして「**Privileged Gateway Intents**」セクションで **MESSAGE CONTENT INTENT** を **ON** にする
4. 「**Save Changes**」をクリック

#### 1.3 Botをサーバーに招待

1. 左メニューの「**OAuth2**」→「**URL Generator**」
2. **SCOPES** で「**bot**」にチェック
3. **BOT PERMISSIONS** で以下にチェック:
   - Send Messages
   - Read Message History
   - View Channels
4. 生成されたURLをコピーしてブラウザで開く
5. 招待するサーバーを選択して「**認証**」

### 2. プロジェクトのセットアップ

```bash
# 仮想環境を作成（推奨）
uv sync
```

### 3. 環境変数の設定

```bash
# テンプレートをコピー
cp .env.example .env
```

`.env` ファイルを編集します。以下で各項目の取得方法を詳しく説明します。

---

#### DISCORD_BOT_TOKEN（必須）

Discord Botのトークンです。

**取得手順:**

1. [Discord Developer Portal](https://discord.com/developers/applications) にアクセス
2. 作成したアプリケーションをクリック
3. 左メニューの「**Bot**」をクリック
4. 「**Token**」セクションの「**Reset Token**」をクリック
5. 確認ダイアログで「**Yes, do it!**」をクリック
6. 表示されたトークンの「**Copy**」をクリック

```env
DISCORD_BOT_TOKEN=your_bot_token_here
```

> **注意**: トークンは一度しか表示されません。忘れた場合は「Reset Token」で再発行してください。トークンは絶対に公開しないでください。

---

#### ALLOWED_USER_IDS（任意）

Botの使用を許可するユーザーのIDです。空欄の場合は全員が使用可能になります。

**取得手順:**

1. Discordアプリを開く
2. 左下の **歯車アイコン**（ユーザー設定）をクリック
3. 「**アプリの設定**」→「**詳細設定**」
4. 「**開発者モード**」を **ON** にする
5. Discordに戻り、自分のアイコンまたはユーザー名を **右クリック**
6. 「**ユーザーIDをコピー**」をクリック

```env
# 1人の場合
ALLOWED_USER_IDS=123456789012345678

# 複数人の場合（カンマ区切り）
ALLOWED_USER_IDS=123456789012345678,987654321098765432
```

---

#### ALLOWED_CHANNEL_IDS（任意）

Botが反応するチャンネルのIDです。空欄の場合は全チャンネルで反応します。

**取得手順:**

1. 開発者モードが ON になっていることを確認（上記参照）
2. Botを使いたいチャンネルを **右クリック**
3. 「**チャンネルIDをコピー**」をクリック

```env
# 1チャンネルの場合
ALLOWED_CHANNEL_IDS=123456789012345678

# 複数チャンネルの場合（カンマ区切り）
ALLOWED_CHANNEL_IDS=123456789012345678,987654321098765432
```

---

#### WORKING_DIRECTORY（任意）

Claude Codeが実行される作業ディレクトリです。Claude Codeはこのディレクトリ内のファイルを読み書きします。

**設定例:**

```env
# Windows
WORKING_DIRECTORY=E:/MyProject/your-project

# macOS/Linux
WORKING_DIRECTORY=/home/user/projects/your-project
```

> **注意**: 存在するディレクトリを指定してください。指定しない場合はBotを起動したディレクトリが使用されます。

---

#### CLAUDE_TIMEOUT（任意）

Claude Codeの応答を待つ最大秒数です。デフォルトは300秒（5分）です。

```env
# 10分に設定
CLAUDE_TIMEOUT=600
```

---

#### BOT_PREFIX（任意）

Botが反応するメッセージのプレフィックスです。

| 設定値 | 動作 | 例 |
|--------|------|-----|
| 空欄 | 全メッセージに反応 | `こんにちは` |
| `!` | `!` で始まるメッセージのみ | `!こんにちは` |
| `claude ` | `claude ` で始まるメッセージのみ | `claude こんにちは` |

```env
# 全メッセージに反応（チャンネル制限推奨）
BOT_PREFIX=

# プレフィックス付きのみ反応
BOT_PREFIX=!
```

---

#### 設定例（完成形）

```env
DISCORD_BOT_TOKEN=your_bot_token_here
ALLOWED_USER_IDS=123456789012345678
ALLOWED_CHANNEL_IDS=111111111111111111
WORKING_DIRECTORY=E:/MyProject/my-app
CLAUDE_TIMEOUT=600
BOT_PREFIX=
```

### 4. 起動

```bash
python main.py
```

起動成功時のログ:
```
2024-01-01 12:00:00,000 [INFO] __main__: Configuration loaded successfully
2024-01-01 12:00:00,000 [INFO] __main__: Starting bot...
2024-01-01 12:00:01,000 [INFO] src.bot: Logged in as YourBot#1234 (ID: 123456789)
2024-01-01 12:00:01,000 [INFO] src.bot: Working directory: E:/MyProject/your-project
```

## 使い方

設定したチャンネルでメッセージを送信すると、Claude Codeが応答します。

```
あなた: このプロジェクトの構造を教えて

Bot: このプロジェクトは以下の構造になっています...
```

### コマンド

| コマンド | 説明 |
|----------|------|
| `reset` | セッションをリセット（会話履歴をクリア） |
| `status` | 現在のセッション情報を表示 |
| `permission` | 権限モードの設定画面を表示 |
| `allow` | このセッションで全ての操作を許可 |
| `deny` | このセッションで全ての操作を拒否 |

### 権限確認

ファイル編集やコマンド実行など、権限が必要な操作を行う場合、Discordにボタンが表示されます:

- **Yes（今回のみ）** - この操作のみ許可
- **Yes, all（このセッション）** - このセッションで全ての操作を許可
- **No** - 操作を拒否

権限モードは `permission` コマンドでいつでも変更できます。

## 設定オプション

| 環境変数 | 必須 | デフォルト | 説明 |
|----------|------|------------|------|
| `DISCORD_BOT_TOKEN` | Yes | - | Discord Botのトークン |
| `ALLOWED_USER_IDS` | No | (全員許可) | 使用を許可するユーザーID |
| `ALLOWED_CHANNEL_IDS` | No | (全チャンネル) | 反応するチャンネルID |
| `WORKING_DIRECTORY` | No | カレントディレクトリ | Claude Codeの作業ディレクトリ |
| `CLAUDE_TIMEOUT` | No | 300 | タイムアウト秒数 |
| `SKIP_PERMISSIONS` | No | false | 新規セッションで権限を自動許可するか |
| `BOT_PREFIX` | No | (なし) | コマンドプレフィックス |

### BOT_PREFIX の動作

| 設定値 | 動作 |
|--------|------|
| 空欄 | 指定チャンネルの全メッセージに反応 |
| `!` | `!` で始まるメッセージのみ反応（例: `!こんにちは`） |

## トラブルシューティング

### "privileged intents" エラー

```
Shard ID None is requesting privileged intents that have not been explicitly enabled
```

**解決方法**: Discord Developer Portal → Bot → 「MESSAGE CONTENT INTENT」を ON にする

### Claude Codeが応答しない

1. Claude Code CLIが正しくインストールされているか確認:
   ```bash
   claude --version
   ```
2. Claude Codeの認証が完了しているか確認:
   ```bash
   claude "hello"
   ```
3. `WORKING_DIRECTORY` が存在するパスか確認

### Botがメッセージに反応しない

1. `ALLOWED_CHANNEL_IDS` が正しいか確認
2. `ALLOWED_USER_IDS` が正しいか確認
3. Botがサーバーに招待されているか確認
4. Botにチャンネルの閲覧権限があるか確認

## ライセンス

MIT License
