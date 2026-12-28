# 判断の記録

- 2026-12-27 A1: 提案一覧の `to_title` は表示時にだけ付ける。リンク先がいま見えなければ `null` とし、画面は題名なしで `type → ID` のみ表示する(見えない記録の題名は出さない)。
- 2026-12-27 A4: 起動拒否のメッセージは変数名と理由(接続先が外部等)だけを示し、パスワードの値は出力しない。
- 2026-12-27 A6: 設定の置き場所の切り替えは環境変数 `LABGRAPH_CONFIG_DIR` 1つにとどめた(A5 の検証で config/ の一時コピーを使うため)。
- 2026-12-28 実LLM: RTX 2070 8 GiB と既存 GGUF の条件では vLLM を使わず、固定版 Ollama を `ollama` profile として追加する。既存の `gpu`(vLLM) profile は残し、Ollama は `internal` ネットワークだけに接続する。
- 2026-12-28 追跡評価: `search_nodes` の返り値は配列のまま維持し、オーケストレーター内部だけ辞書相当へ正規化する。権限判定や返却形式は変更しない。
- 構成整理: 入口を labgraph.py に統一。Web・AI・MCP はサブプロセスではなく features/commands.py の execute() を直接呼ぶ(権限の経路は同じ。ツールごとの60秒タイムアウトは無くなる)。
- トップダウンの条件を docs/ARCHITECTURE.md に定義し、tests/test_architecture.py で守る。
- 2026-12-28 根拠添付: `search_nodes` の配列は維持し、LLM向けの結果に本文なしの `related` を追加する。
