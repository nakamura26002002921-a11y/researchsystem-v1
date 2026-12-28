# トップダウンの条件

`labgraph.py` から読み始めて、下へ下へと追えば全体が分かる状態を保つためのルールです。
`tests/test_architecture.py` が検査します(`uv run pytest -q tests/test_architecture.py`)。
テストが落ちたら、条件を緩めずにコードを直します。条件を変える場合は、この文書とテストを一緒に直します。

対象は `labgraph.py`、`features/`、`lib/` の Python ファイルです。`tests/`、`deploy/`、`web/static/` は対象外です。

## 1. 依存は上から下への一方向

下の表で、**自分より下の行にあるモジュールだけ** を import できます。

| 行(上ほど入口) | モジュール |
|---|---|
| 入口 | `labgraph` |
| 機能の入口 | `features.web` `features.evaluate` |
| 機能の中間 | `features.agent` `features.mcp_server` `features.web_startup` |
| 機能の部品 | `features.commands` `llm` `agent_tools` `agent_evidence` `agent_format` `agent_prefetch` `web_models` `eval_questions` `eval_report` `seed` |
| 取り込み | `lib.importer` |
| 提案 | `lib.proposals` |
| 記録と来歴 | `lib.nodes` `lib.graph` |
| 権限と認証 | `lib.access` `lib.auth` |
| 土台 | `lib.config` `lib.db` |

- 同じ行どうしは import できません(循環を防ぐ)。
- `labgraph.py` が使えるのは `features/` だけです(`lib/` への飛び越しは不可)。`features/` は `lib/` のどこでも使えます。
- 関数の中で書く遅延 import にも同じルールが適用されます。
- 相対 import と `importlib` は使いません。
- 新しいファイルは、テストの `LAYERS` に登録しないと落ちます。どの行に置くかを先に決めます。
- 正となる表はテストの `LAYERS` です。

## 2. SQL は `lib/` だけ

`labgraph.py` と `features/` では、次を禁止します。

- SQL 文の文字列(`SELECT … FROM`、`INSERT INTO`、`UPDATE … SET`、`DELETE FROM`、`CREATE TABLE`、`PRAGMA` など)
- `.execute()` `.executemany()` `.executescript()` の呼び出し
- `import sqlite3`

例外は `features/seed.py`(架空データの初期投入)だけです。
`features/` が `lib.db.connect()` で接続を開き、`lib/` の関数に渡すのは可です。
コマンドを実行する `execute("search", ...)` は、オブジェクトのメソッドではないので対象外です。

## 3. 呼ぶ関数が上、呼ばれる関数が下

同じファイル内で、**関数 A の本体が関数 B を参照するなら、B は A より下** に書きます。
呼び出しだけでなく、`handler=run_seed` のように値として渡す場合や、lambda 内の参照も含みます。

```python
def main():        # OK: 呼ぶ側が上
    helper()

def helper():
    pass
```

次は対象外です。Python がファイルを読み込む時点で、相手が定義済みでなければならないためです。

- デコレータ、引数の既定値、型注釈(例: `Depends(current_user)`)
- 関数の外の定数や表(例: `COMMANDS` が参照する `_create_node` は表より上に書く)
- import 時に関数を呼んで作る値(例: `lib/auth.py` の `_DUMMY`)は、ファイルの末尾に置く

自分自身の再帰は可です。2つの関数が互いを呼ぶ形は書けません。
クラスのメソッドの順序と、関数の中の入れ子の関数は検査しません。

## 4. 1ファイル 200 行以内、1行 120 文字以内

行数は空行とコメントを含みます。1行の文字数制限は、行を詰めて200行に収める抜け道を防ぐためです。
超えたら、まとまりのある処理を別ファイルに分けて `LAYERS` に登録します。

## テストでは守れないこと(レビューで確認する)

- 入口の関数を読むだけで処理の流れが分かるか
- 1つの関数が1つの仕事だけをしているか、名前が中身を表しているか
- 権限の判定が `lib/` にだけあるか(挙動は `tests/test_permissions.py` などが確認する)
- `getattr` や文字列指定の呼び出しで、ルールを回避していないか
