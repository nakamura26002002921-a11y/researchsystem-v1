# トップダウンを保ってコードを追加するマニュアル

前提: `tests/test_architecture.py` があること。

## 手順

### 0. 始める前に
- `AGENTS.md` は読むだけにして、書き換えない。
- 次を実行し、変更前の時点で全部通ることを確かめる。通らなければ、追加を始めずに報告する。

```bash
~/.local/bin/uv run pytest -q
```

### 1. 読む(この順で、必要な所だけ)
1. `README.md` の「コードの読み方」
2. `labgraph.py`(入口。コマンドの振り分け)
3. `features/agent.py`(AI のオーケストレーター: `ask` → `orchestrate` → `run_loop`)
4. 追加先のファイル(データ操作なら、まず `features/commands.py`)

### 2. 置き場所を決める(コードを書く前)

| 追加したいもの | 書く場所 | 例 |
|---|---|---|
| データの読み書き | `lib/` の関数 + `features/commands.py` の `COMMANDS` | 例A |
| 新しい機能(サブコマンド) | `features/新ファイル.py` + `labgraph.py` | 例B |
| Web の API | `features/web_xxx.py` + `features/web.py` | 例C |
| AI が使うツール | `features/agent_tools.py` + `config/workflows/*.yaml` | 例D |

- SQL と権限の判定は `lib/` に書く。
- 新しいファイルは、`tests/test_architecture.py` の `LAYERS` に登録する。`LAYERS` は**上の行ほど土台**です(`AGENTS.md` の表とは上下が逆)。置く行は、そのファイルが import するモジュールより後の行で、そのファイルを import する側より前の行です。
- 足すと200行を超えるファイルには足さず、先に新しいファイルを決める(`wc -l ファイル名` で確認)。

### 3. 実装する
- import は上位から下位へだけ。同じ行どうしは不可。
- 呼ぶ側を上、呼ばれる側を下に書く。定数・表・デコレータ・引数の既定値で使うものは、使う側より上。
- 1ファイル200行以内、1行120文字以内。
- 指示された機能だけを足し、テストを1本以上 `tests/` に書く。

### 4. 検証する

```bash
~/.local/bin/uv run pytest -q tests/test_architecture.py   # 条件
~/.local/bin/uv run pytest -q                              # 全体
```

落ちたら**コード側を直す**。テストで変えてよいのは、`LAYERS` の既存の行にモジュール名を足すことだけ。
上限値、SQL の例外、行の構成を変えたいときは、人に確認する。

| 失敗メッセージ | 直し方 |
|---|---|
| `LAYERS に登録してください` | 手順2のとおり行を選んで登録する |
| `下位ではないので import できない` | 呼ぶ向きを逆にするか、必要な関数を引数で受け取る |
| `直接使わず features/ を通す` | `labgraph.py` からは `features/` の関数を呼ぶ |
| `SQL 文は lib/ に書く` / `.execute は lib/ だけ` | SQL を `lib/` の関数に移す |
| `A() は B() より下に書く` | 関数 A を関数 B の下へ移す |
| `N 行` / `N 文字` | まとまりのある処理を下位の層の新ファイルに分ける / 折り返す |

### 5. 記録する
`docs/PROGRESS.md` に「やったこと / 実行したコマンドと結果 / 未解決」を追記し、`git commit` する。

---

## 追加例(見える記録を型ごとに数える)

4つをすべて足した状態で、全テストが通ることを確認しています。B〜D は A が前提です。

### 例A: データ操作コマンド

`lib/stats.py`(新規)。見える記録だけを数えるので、件数から非公開の記録は推測できません。

```python
"""記録の集計。見える記録だけを数える(件数から非公開の記録を推測させない)。"""
from lib.access import Actor, can_view, member_projects
from lib.db import audit


def count_by_type(conn, actor: Actor) -> dict[str, int]:
    projects = member_projects(conn, actor.user_id)
    counts: dict[str, int] = {}
    for row in conn.execute("SELECT * FROM nodes"):
        if can_view(conn, actor, row, projects):
            counts[row["type"]] = counts.get(row["type"], 0) + 1
    audit(conn, actor, "count_by_type")
    return counts
```

`features/commands.py`: import に `stats` を足し、`COMMANDS` に1項目足します。CLI の引数は自動でできます。

```python
from lib import graph, importer, nodes, proposals, stats
```

```python
    "count_by_type": Command(
        "見える記録の型ごとの件数", {},
        lambda c, a, p: stats.count_by_type(c, a)),
```

`tests/test_architecture.py` の `LAYERS`:

```python
    ["lib.nodes", "lib.graph", "lib.stats"],
```

`tests/test_stats.py`(新規):

```python
from tests.base import SeededCase


class Stats(SeededCase):
    def test_counts_only_visible_records(self):
        before = self.ok("count_by_type", "tanaka")
        self.ok("create_node", "sato", type="note", title="非公開メモ")  # 既定は private
        self.assertEqual(self.ok("count_by_type", "tanaka"), before)
```

### 例B: 新しいサブコマンド

`features/report.py`(新規)。入口の `main` が上です。

```python
"""型ごとの件数を1行ずつ表示する。"""
import sys

from features.commands import execute, is_error


def main(user: str) -> int:
    result = execute("count_by_type", user)
    if is_error(result):
        print(result["error"], file=sys.stderr)
        return 1
    print_counts(result)
    return 0


def print_counts(counts: dict) -> None:
    for name, count in sorted(counts.items()):
        print(f"{name}: {count}")
```

`labgraph.py`: `run_xxx` は `build_parser` より下に書き、`build_parser` に1行足します。

```python
def run_report(args) -> int:
    from features import report
    return report.main(args.user)
```

```python
    add("report", run_report, "型ごとの件数を表示する").add_argument("--user", required=True)
```

`LAYERS`: `features.commands` を使うので、中間の行(`features.agent` の行)に `features.report` を足します。

### 例C: Web の API

`web.py` は上限に近いので、API は別ファイルに書きます。`web.py` を import すると逆向きになるため、必要な関数は引数で受け取ります。

`features/web_stats.py`(新規):

```python
"""集計の API。web.py が build_router() を呼んで登録する。"""
from fastapi import APIRouter, Depends


def build_router(current_user, run) -> APIRouter:
    router = APIRouter()

    @router.get("/api/stats")
    def stats(user=Depends(current_user)):
        return run("count_by_type", user)

    return router
```

`features/web.py`: import を足し、ファイル末尾の `app.mount("/", ...)` の**直前**で登録します。
`app.mount("/")` より後に登録した API は、静的ファイル配信に隠れます。

```python
from features.web_stats import build_router
```

```python
app.include_router(build_router(current_user, run))
app.mount("/", StaticFiles(directory=ROOT / "web" / "static", html=True), name="web")
```

`LAYERS`: 部品の行(`features.commands` の行)に `features.web_stats` を足します。
テストは、未ログインで 401、ログイン後に 200 になることを確認します。

### 例D: AI が使うツール

`features/agent_tools.py` の `TOOL_SPECS` に1項目足します。

```python
    "count_records": {
        "command": "count_by_type", "description": "記録の型ごとの件数を数える",
        "parameters": _schema([])},
```

使わせるワークフロー(例: `config/workflows/explain_decision.yaml`)の `tools` に `- count_records` を足します。
AI に直接書き込ませるツールは足さないでください(書き込みは `propose` だけ)。

MCP は読み取り専用の3ツールと決まっていて、テストもそれを確認しています。増やすときは先に人に確認します。
