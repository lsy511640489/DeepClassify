# DeepClassify — ローカルコードプロジェクト管理エージェント

> プロジェクトをドラッグ → 自動スキャン → AI分類 → ドキュメント生成 → 意味検索 → AIチャット
> 完全ローカル実行。コードがマシンから出ることはありません。

[中文](README.md) | [English](README.en.md) | **日本語**

---

## 目次

- [概要](#概要)
- [クイックスタート](#クイックスタート)
- [使用方法](#使用方法)
- [設定](#設定)
- [AI分類](#ai分類オプション)
- [AIチャット](#aiチャット)
- [分類体系](#分類体系)
- [ビルドとパッケージング](#ビルドとパッケージング)
- [よくある質問](#よくある質問)
- [ディレクトリ構造](#ディレクトリ構造)
- [技術スタック](#技術スタック)

---

## 概要

DeepClassify は**ローカルファースト**のインテリジェントなコードプロジェクト管理エージェントです。プロジェクトフォルダを指定のディレクトリにドラッグするだけで、システムが自動的にスキャン・分類・ドキュメント生成・ベクトルインデックス作成を行います。その後、自然言語でプロジェクトライブラリを検索したり、AIとチャットしてプロジェクトの詳細を質問したりできます。

### 主要機能

| 機能 | 説明 |
|------|------|
| 🔍 **自動スキャン** | ファイル構造、言語分布、フレームワーク、ビルドシステム、依存関係を識別 |
| 🏷️ **AI分類** | LLMがソースコードを読み取り、3階層の分類を自律的に判断 |
| 📝 **ドキュメント生成** | プロジェクトタイプに応じたカスタムMarkdownドキュメント（Jinja2テンプレート） |
| 🤖 **意味検索** | ハイブリッド検索（ベクトル + 全文キーワード）RRF融合ランキング |
| 💬 **AIチャット** | RAGコンテキストによるストリーミングチャット、プロジェクト固有の質問に回答 |
| 🖥️ **デスクトップアプリ** | ネイティブWindowsクライアント（Avalonia .NET）、知識グラフ可視化 |
| 🌐 **Web UI** | ブラウザベース、レスポンシブデザイン、ダークモード対応 |

### デュアルクライアントアーキテクチャ

```
┌─────────────────────────┐   ┌─────────────────────────┐
│  Desktop UI (Avalonia)  │   │  Web UI (React)         │
│  • ネイティブWindows    │   │  • ブラウザベース        │
│  • 知識グラフ可視化      │   │  • ダークモード          │
│  • AIチャット内蔵        │   │  • 力指向グラフ         │
│  • ピンクテーマ          │   │  • レスポンシブレイアウト│
└───────────┬─────────────┘   └───────────┬─────────────┘
            │        HTTP REST + SSE       │
            │    127.0.0.1:8765/api/v1     │
            └──────────────┬───────────────┘
                           │
               ┌───────────▼───────────┐
               │   FastAPI Backend     │
               │   • イベント駆動 Pipe │
               │   • 3段階分類器       │
               │   • ハイブリッドRAG   │
               │   • WebSocketプッシュ │
               └───────────┬───────────┘
                           │
               ┌───────────▼───────────┐
               │  SQLite + ChromaDB    │
               │  + ファイルシステム    │
               └───────────────────────┘
```

---

## クイックスタート

### 必要条件

| 依存関係 | バージョン | 説明 |
|----------|------------|------|
| Python | ≥ 3.12 | [uv](https://docs.astral.sh/uv/) で管理 |
| uv | 最新 | Python パッケージマネージャー（必須） |
| Node.js | ≥ 18 | Web フロントエンドビルド（オプション） |
| .NET SDK | 10.0 | デスクトップアプリビルド（オプション） |
| Ollama | 最新 | ローカルAI分類（推奨） |

### 1. uv のインストール

```bash
# Windows PowerShell:
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS / Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Ollama のインストール（推奨）

[ollama.com](https://ollama.com) からダウンロードしてインストールし、モデルをプル：

```bash
ollama pull llama3.1
```

> Ollama がなくても全機能が使用可能です。分類は30種類以上のプロジェクトタイプをカバーする内蔵ルールエンジンにフォールバックします。

### 3. プロジェクトのインストール

```bash
cd deepClassify

# Python 依存関係をインストール
uv sync

# Web フロントエンド依存関係をインストール（オプション）
cd web_ui && npm install && cd ..
```

### 4. 初期化

```bash
uv run python scripts/setup.py
```

### 5. 起動

```bash
# バックエンド起動
uv run python -m src.main
# → http://127.0.0.1:8765

# Web フロントエンド起動（別ターミナル、オプション）
cd web_ui && npm run dev
# → http://localhost:5173
```

### 6. インターフェースを開く

- **Web UI**: http://localhost:5173
- **Desktop UI**: [ビルドとパッケージング](#ビルドとパッケージング) を参照してデスクトップクライアントをコンパイル
- **API ドキュメント**: http://127.0.0.1:8765/docs （FastAPI 自動生成）

---

## 使用方法

### プロジェクトの追加

任意のコードプロジェクトフォルダを `data/inbox/` にドロップ：

```
data/inbox/MySTM32_Project/    ← ここにドロップ
data/inbox/AI_Agent_Demo/      ← ここにドロップ
```

システムが新しいプロジェクトを自動検出し（10秒のデバウンス）、7ステップのパイプラインを実行：

```
プロジェクト検出
  → ① DBレコード作成
  → ② 指紋スキャン（ファイル、言語、フレームワーク、依存関係、ソースサンプル）
  → ③ AI分類（プリフィルタ → LLM判定 → 検証）
  → ④ LLMサマリー生成
  → ⑤ Markdownドキュメントレンダリング（カテゴリ別テンプレート）
  → ⑥ data/projects/{l1}/{l2}/ にエクスポート
  → ⑦ ベクトルインデックス（ChromaDB + SQLite FTS5）
```

進捗はWebSocket経由でフロントエンドにリアルタイムプッシュされます。

### ダッシュボード

- 統計カード（総数 / 完了 / 処理中 / カテゴリカバレッジ）
- カテゴリ分布円グラフ（recharts）
- 力指向知識グラフ可視化
- 最近のプロジェクト一覧（リアルタイム更新）

### プロジェクトの閲覧

- 左側にファイルツリー（`data/projects/` の階層構造）
- 右側に Markdown ドキュメントレンダリング
- プロジェクトカードをクリックして詳細へ

### 意味検索

自然言語でプロジェクトライブラリを検索：

- `"FOC モーター制御"` → STM32 モーター制御プロジェクトを検索
- `"LangChain マルチエージェント"` → AI Agent プロジェクトを検索
- `"Vivado Zynq HLS"` → FPGA プロジェクトを検索

結果はハイブリッド検索スコア（意味 + キーワード RRF 融合）でランク付けされ、マッチ箇所がハイライトされます。

### プロジェクト詳細

- **ドキュメントタブ**: 自動生成された Markdown ドキュメント（オンライン編集・ダウンロード対応）
- **情報タブ**: メタデータ、分類パス、信頼度、判断理由
- **操作**: 再分類 / プロジェクト削除

### AI チャット

Desktop UI に内蔵されたストリーミング AI チャット：

- RAG 検索結果に基づいてプロジェクト関連の質問に回答
- SSE ストリーミング出力（推論過程をリアルタイム表示）
- マルチプロバイダー: DeepSeek / Ollama / Claude
- 生成の中断が可能

### 設定

- **ピンクモード**: アクセントカラー切替（スカイブルー ←→ ピンク）
- **LLM 設定**: API キー、モデル、ベースURL を視覚的に設定
- **システム状態**: バージョン、ベクトルチャンク数、登録イベント数
- **データ管理**: 全インデックス再構築 / ベクトルストアリセット

---

## 設定

`config.yaml` を編集：

```yaml
watch:
  inbox_path: "./data/inbox"
  debounce_seconds: 10

classifier:
  llm_provider: "deepseek"       # deepseek | ollama | claude | none
  deepseek_model: "deepseek-chat"
  deepseek_base_url: "https://api.deepseek.com"
  ollama_model: "llama3.1"
  ollama_base_url: "http://localhost:11434"
  claude_model: "claude-fable-5"
  confidence_threshold: 0.6
  use_llm: true

rag:
  embedding_model: "all-MiniLM-L6-v2"
  chunk_size: 1000
  chunk_overlap: 200
  top_k: 10

storage:
  database_url: "sqlite+aiosqlite:///data/database.sqlite"
  projects_root: "./data/projects"
  vectordb_path: "./data/vectordb"

api:
  host: "127.0.0.1"
  port: 8765
```

環境変数による上書き（`DEEPC_` プレフィックス）：

```bash
export DEEPC_LLM_PROVIDER=claude
export DEEPC_API_PORT=8080
```

API キーは Desktop UI の設定画面からも設定可能で、`data/llm_config.json` に保存されます。

---

## AI 分類（オプション）

### 3段階アーキテクチャ

```
Stage 1: ルールプリフィルタ → ハードシグナルの手がかりを抽出（.ioc / package.json / CMakeLists.txt…）
    ↓
Stage 2: ★ AI 分類 → LLMが主要ソースファイル + 指紋の手がかりを読み取り、自律的にタイプを判定
    ↓
Stage 3: ルール検証 → AI出力とハードシグナルをクロスチェック、矛盾時は信頼度を低下
```

AI は `taxonomy.yaml` に存在しない新しいサブカテゴリを作成できます。AI が利用できない場合は、25以上の優先度ルールに自動フォールバックします。

### DeepSeek API の使用

```yaml
classifier:
  llm_provider: "deepseek"
  deepseek_model: "deepseek-chat"
```
`DEEPSEEK_API_KEY` 環境変数が必要です。

### ローカル Ollama の使用

```bash
ollama pull llama3.1
```
デフォルト設定 `llm_provider: "ollama"` — 追加設定不要。

### AI なしの場合

```yaml
classifier:
  use_llm: false
```
30種類以上のプロジェクトタイプをカバーする内蔵ルールエンジンを使用（STM32 / ESP32 / Arduino / Zynq / React / LangChain など）。

---

## AI チャット

Desktop UI に内蔵された ChatView がストリーミング AI 会話（SSE）をサポート：

```
ユーザー: "foc_motor_ctrl はどのペリフェラルを使用していますか？"
    │
    ├── RAG が関連ドキュメントチャンクを検索
    ├── コンテキストプロンプトを組み立て
    └── LLM が応答をストリーミング（推論過程をリアルタイム表示）
```

- **マルチプロバイダー**: DeepSeek / Ollama / Claude
- **ストリーミング**: SSE（Server-Sent Events）、トークンごとのレンダリング
- **推論表示**: LLM の思考過程を灰色のイタリックで表示
- **中断可能**: いつでも生成を停止

---

## 分類体系

`taxonomy.yaml` を編集して分類ツリーをカスタマイズ可能。9つの最上位カテゴリと50以上のサブカテゴリをプリセット：

| カテゴリ | サブカテゴリ例 |
|----------|---------------|
| 🖥️ embedded | STM32 (モーター制御/IoT/通信/表示/電源), ESP32, Arduino, Zynq, RISC-V |
| 🧠 ai-ml | Agent (LangChain/Multi-Agent), LLM, コンピュータビジョン, NLP, 学習パイプライン |
| 🌐 web | React, Vue, FastAPI, Next.js, Express, ブラウザ拡張 |
| 📱 mobile | Flutter, React Native, Android, iOS |
| 🎮 fpga | Verilog, VHDL, Vivado, HLS, SystemVerilog |
| ⚙️ system | Linuxカーネル, ドライバ, RTOS, ブートローダー |
| 🛠️ tool | CLI, 自動化, DevOps, データ分析 |
| 📦 library | C/C++, Python, その他 |
| 📁 other | 未分類 |

---

## ビルドとパッケージング

詳細は [`BUILD.md`](BUILD.md) を参照。

### Python バックエンド (PyInstaller)

```bash
pyinstaller --onefile --name backend \
  --add-data "taxonomy.yaml:." \
  --add-data "src/documentor/templates:templates" \
  --hidden-import chromadb \
  --collect-data chromadb \
  --collect-data sentence_transformers \
  src/main.py
```

### Desktop UI (.NET Publish)

```bash
dotnet publish desktop_ui/DeepClassify.App/DeepClassify.App.csproj \
  -c Release -r win-x64 --self-contained true -o publish/
```

出力: `publish/DeepClassify.App.exe`

---

## よくある質問

### Q: プロジェクトをドロップしても何も起こりませんか？

1. プロジェクトが `data/inbox/` にあることを確認
2. デフォルトのデバウンスは10秒 — 10〜15秒待つ
3. プロジェクトに3つ以上のソースファイルまたはプロジェクト設定ファイルが必要
4. ターミナルログを確認

### Q: 検索結果が返ってこない？

1. プロジェクトステータスが「完了」であることを確認
2. 設定ページで「全インデックス再構築」をクリック
3. 埋め込みモデルの読み込みに失敗しても、キーワード検索は動作します

### Q: AI 分類が動作しない？

1. Ollama が実行中か確認: `ollama list`
2. または DeepSeek API キーを設定
3. オフラインの場合は `use_llm: false` に設定

### Q: ChromaDB エラー？

```bash
rm -rf data/vectordb/
```
その後、設定ページから全インデックスを再構築。

### Q: データのバックアップ方法は？

```bash
# バックアップ
cp -r data/ data_backup_$(date +%Y%m%d)/

# 復元
cp -r data_backup_20250621/ data/
```

### Q: 分類体系の変更方法は？

`taxonomy.yaml` を編集 — 即座に反映され、再起動は不要です。

---

## ディレクトリ構造

```
deepClassify/
├── README.md                    # 中国語 README
├── README.en.md                 # 英語 README
├── README.ja.md                 # 日本語 README（本ファイル）
├── LICENSE                      # GPLv3
├── BUILD.md                     # ビルドと配布ガイド
│
├── config.yaml                  # 設定ファイル
├── taxonomy.yaml                # 分類体系定義（編集可能）
├── pyproject.toml               # Python プロジェクトメタデータ
├── Makefile                     # 共通コマンド
│
├── src/                         # Python バックエンド
│   ├── main.py                  # エントリポイント
│   ├── pipeline.py              # コアパイプラインオーケストレーション
│   ├── api/                     # FastAPI ルート + WebSocket
│   ├── scanner/                 # プロジェクト指紋（50+言語, 35+フレームワーク）
│   ├── classifier/              # 3段階分類（AI主導 + 25ルール）
│   ├── documentor/              # Jinja2 テンプレートドキュメント生成
│   ├── rag_engine/              # ハイブリッド検索（ChromaDB + FTS5 + RRF）
│   ├── storage/                 # SQLAlchemy ORM + SQLite
│   ├── watch_service/           # ファイルシステム監視
│   └── utils/                   # 設定 / ログ / イベントバス
│
├── desktop_ui/                  # Desktop UI（Avalonia .NET 10）
│   └── DeepClassify.App/
│       ├── Views/               # AXAML ページ（6）
│       ├── ViewModels/          # MVVM ViewModel（8）
│       ├── Services/            # ApiClient + ThemeService
│       └── Models/              # DTO レコード
│
├── web_ui/                      # Web UI（React 19 + Vite 8）
│   └── src/
│       ├── pages/               # 5 ルートページ
│       ├── components/          # Layout / Sidebar / KnowledgeGraph
│       ├── stores/              # Zustand 状態管理
│       └── hooks/               # useWebSocket
│
├── design-assets/               # 設計資産と再利用ガイド
│   ├── README.md                # 設計資産再利用ドキュメント
│   └── BLOG.md                  # 技術ブログ記事
│
├── docs/                        # 設計ドキュメント
│   ├── ARCHITECTURE.md          # 完全アーキテクチャドキュメント
│   ├── RAG.md                   # RAG システム設計
│   └── EMBEDDING_MODEL.md       # 埋め込みモデルガイド
│
├── scripts/                     # ビルド・初期化スクリプト
├── tests/                       # テスト
│
├── data/                        # ランタイムデータ
│   ├── inbox/                   # → プロジェクトをここにドロップ
│   ├── projects/                # アーカイブ（カテゴリ別に整理）
│   ├── vectordb/                # ChromaDB ベクトルストア
│   ├── logs/                    # ログ
│   └── database.sqlite          # プロジェクトメタデータ
│
└── images/                      # スクリーンショット
```

---

## 技術スタック

| 層 | 技術 | 説明 |
|----|------|------|
| **Desktop UI** | Avalonia 12 + .NET 10 + CommunityToolkit.Mvvm | ネイティブデスクトップクライアント、MVVM |
| **Web UI** | React 19 + TypeScript 6 + Vite 8 + Tailwind 4 + Zustand | レスポンシブWebインターフェース |
| **Backend** | Python 3.12+ / FastAPI / SQLAlchemy / aiosqlite | 非同期 REST API |
| **Vector DB** | ChromaDB + SQLite FTS5 | ハイブリッド意味 + キーワード検索 |
| **Embedding** | sentence-transformers (all-MiniLM-L6-v2) | 384次元、オフライン、約80MB |
| **LLM** | DeepSeek / Ollama / Claude（3プロバイダー） | 切替可能、AI分類 + チャット |
| **Doc Gen** | Jinja2 | プロジェクトタイプ別カスタムテンプレート |
| **Watch** | watchdog | ファイルシステム監視 + デバウンス |
| **Packaging** | PyInstaller / .NET Publish | 単一ファイルバックエンドexe / 自己完結型デスクトップ |

---

## コマンド

```bash
make install      # uv sync で依存関係をインストール
make setup        # data/ とデータベースを初期化
make start        # バックエンド起動
make start-ui     # Web フロントエンド起動
make dev          # バックエンドとフロントエンドを同時起動
make test         # テスト実行
make lint         # コードリント
make clean        # キャッシュクリーン
```

---

*DeepClassify v0.1.0 — ローカルコードプロジェクトを、インテリジェントに管理 · GPLv3 License*
