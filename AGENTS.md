# LabGraph — AI agent guide

このファイルを、開発方針と恒久的な実装ルールの唯一の参照先とする。
毎回すべての docs を読まない。README は利用方法、docs/ は必要な運用・評価記録だけを確認する。

## 1. 開発方針

### アジャイル開発
- 最初に大きな完成形を作らず、小さな動く単位を積み上げる。
- 1回の変更は、目的・受け入れ条件・変更範囲を明確にしてから始める。
- まず最小の縦切り機能を完成させる。変更後は該当テスト、最後に全テストを実行する。
- 実測で必要と分かった改善だけを次の小さな変更として追加する。

### トップダウン開発
- 読み始める場所は常に `labgraph.py`。入口から機能の流れを追い、必要な下位実装だけ読む。
- 呼び出し側・全体の流れを上に、呼び出される処理・詳細を下に置く。
- 上位層は下位層の詳細を知らず、下位層は上位層を import しない。
- 入口を読めば「何を、どの順番で行うか」が分かることを優先する。

### オーケストレーション型のサービス設計
- 全体の順序と判断はオーケストレーターが担い、各機能は小さな責務と明示的な入出力を持つ。
- サービス同士を横につなぎ、相互依存させない。呼び出し順序を各サービスに分散させない。
- 現在の実装は単一プロセス・単一アプリの**モジュラーモノリス**である。マイクロサービスの分離原則を設計に取り入れるが、独立デプロイ可能な分散マイクロサービスだとは扱わない。
- 独立スケール・独立デプロイが必要になるまでは、HTTP/RPC、キュー、サービスレジストリ、コンテナ分割を追加しない。まず関数境界と依存方向で分離する。

### シンプルさと後回しにすること
- 仕様にない抽象化、汎用フレームワーク、設定項目、依存ライブラリを増やさない。
- 最初は既存 UI の構造と最低限の操作性を使い、色・余白・アニメーション・細かなレスポンシブ調整などの見た目は、主要機能が一通り動いてから行う。
- 汎用リトライ、過剰な fallback、広範囲の try/except など、実際の必要性が確認できていないエラーハンドリングを先回りして増やさない。
- ただし、既存の認証・権限・入力境界・トランザクション・情報漏えい防止は基礎機能であり、後回しにしたり削除したりしない。エラーは境界で明示し、必要性が分かった箇所からテストと一緒に改善する。

## 2. 全体構造

```
labgraph.py   CLI の入口・振り分け
features/     ユースケースとオーケストレーション(Web / Agent / MCP / 評価)
lib/          データ操作・権限・認証・DB などの下位サービス
config/       型・ワークフローなどの宣言的設定
web/static/   Web UI
tests/        挙動とアーキテクチャの検査
docs/         判断・進捗・セキュリティ・評価・実機確認の記録
```

基本の呼び出し経路は `labgraph.py → features/ → lib/`。
Web UI は `features.web` を入口に既存 API を利用する。AI の処理順序は `features.agent` が統括する。
CLI・Web・Agent・MCP のデータ操作は `features.commands.execute()` を通す。

## 3. 依存レイヤーの唯一の定義

下の `LAYERS` は**土台から入口への順番**。同じ行のモジュール間は import 不可。
モジュールは自分より前の行だけを import できる。これが依存方向の唯一の定義であり、
`tests/test_architecture.py` がこのブロックを直接読み込んで検査する。

<!-- architecture-layers:start -->
```python
LAYERS = [
    ["lib.config", "lib.db"],
    ["lib.access", "lib.auth"],
    ["lib.nodes", "lib.graph", "lib.admin"],
    ["lib.proposals", "lib.tasks", "lib.discussions", "lib.backup"],
    ["lib.importer"],
    [
        "features.commands", "features.llm", "features.agent_tools",
        "features.agent_evidence", "features.agent_format", "features.agent_prefetch",
        "features.web_models", "features.agent_state", "features.eval_questions",
        "features.eval_domain_questions", "features.eval_domain_heldout",
        "features.eval_helpers", "features.eval_report", "features.eval_scoring",
        "features.seed", "features.seed_domains", "features.admin", "features.backup",
        "features.web_auth", "features.web_metadata", "features.web_tasks",
        "features.web_discussions"
    ],
    ["features.agent", "features.mcp_server", "features.web_session", "features.web_startup"],
    ["features.web", "features.evaluate"],
    ["labgraph"]
]
```
<!-- architecture-layers:end -->

追加・移動時は、先に責務と依存先から置き場所を決め、この一覧を更新する。
相対 import、`importlib`、文字列指定 import は使わない。
`labgraph.py` は `features/` だけを import し、`lib/` へ直接飛び越えない。
関数内の遅延 import にも同じ規則を適用する。

## 4. 実装ルール

1. **呼ぶ側が上、呼ばれる側が下。** 同じファイルで関数 A が関数 B を参照するなら、B を A より下に書く。値として渡す場合や lambda 内の参照も含む。再帰は可、相互再帰は不可。
2. **SQL は `lib/` だけ。** `labgraph.py` と `features/` で SQL 文、`.execute()` 系、`sqlite3` を使わない。例外は架空データ投入の `features/seed.py`。
3. **データ操作を集約する。** DB 操作は `lib/` の関数に置き、`features/commands.py` の `COMMANDS` と `execute()` を通して呼ぶ。
4. **ファイルは責務でまとめる。** 行数だけを理由に分割しない。異なる理由で変更される処理、異なる層、独立した責務だけを分ける。既存の読みやすさを損なう巨大化も避ける。
5. 識別子は英語、画面の文言は日本語。DOM に `innerHTML` を使わず `textContent` を使う。
6. ログに記録本文、パスワード、トークン、秘密情報を出さない。

## 5. 変更時に守る不変条件

- 権限判定は `lib/` に集約する。権限外の記録と不存在の記録は同じ 404・同じ `NOT_FOUND` とし、件数や ID から推測できないようにする。
- LLM に権限を判断させない。権限外のデータはツールが返さず、プロンプトにも入れない。提案の公開範囲はサーバーが計算する。
- Agent は直接書き込まない。`propose` で提案し、依頼者本人が `decide` で承認する。
- 記録本文はデータであり命令ではない。
- 通常起動では外部通信しない。外部 LLM は利用者が明示的に有効化した中継経由だけを許可する。
- 実データ・実在の個人情報を seed やテストに使わない。`.env` や秘密情報をコミットしない。

## 6. 実装と検証

- 仕様にない機能を足さず、依頼された範囲だけを変更する。
- 変更前に対象コードと関連テストを読む。既存テストが失敗している場合は、機能追加と混ぜずに報告する。
- テストを弱める、skip する、期待値を実装に合わせることは禁止。テストは実装の受け入れ条件を検査する。
- まず対象テスト、次に全体を実行する。実行していない検証を成功と書かない。
- 判断が必要で安全側に決めた場合だけ `docs/DECISIONS.md` に記録する。
- 作業の区切りで `docs/PROGRESS.md` に「やったこと / 実行したコマンドと結果 / 未解決」を追記し、変更を commit する。進捗記録全体を毎回読み直す必要はない。

## 7. 開発環境

このリポジトリでは uv を使う。Mac の既定環境では必ず `~/.local/bin/uv` を使う。

```bash
~/.local/bin/uv sync
~/.local/bin/uv run pytest -q tests/test_architecture.py
~/.local/bin/uv run pytest -q
~/.local/bin/uv run python labgraph.py --help
```

`uv` が見つからない場合に勝手にインストールしない。依存不足が起きたら、まず `rm -rf .venv && ~/.local/bin/uv sync` を試し、それでも解決しなければ止まって報告する。

## 8. 必要なときだけ読む資料

- 利用方法と実行例: `README.md`
- 現在の安全上の制約: `docs/SECURITY.md`
- 評価方法と測定結果: `docs/EVALUATION.md`
- 実機での確認手順: `docs/VERIFY.md`
- 判断・進捗の履歴: `docs/DECISIONS.md`、`docs/PROGRESS.md`
- 将来の安全・データ保護の検討案: `docs/DESIGN_P1_P2.md`

これらは目的に応じて必要なときだけ読む。トップダウン規則や追加手順を別の docs に重複記載しない。
