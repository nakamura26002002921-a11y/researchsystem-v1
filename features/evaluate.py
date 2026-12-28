"""評価: 質問10問を AI に聞き、根拠の再現率・誤った引用の数・応答時間を測る。

使い方: python3 labgraph.py eval [--user suzuki] [--db パス] [--trace]
- 正解の根拠は import_key で持つ(記録IDはランダムなので、実行時に ID へ変換する)。
- うち2問は「記録が見つかりません」が正解。
- --trace はツールの入出力・回答本文も保存する(保存先は Git 管理外にすること)。
- LLM_MODE=mock の数値は LLM の性能ではない(配管の確認)。

読む順: run → evaluate_question → ask → score_result
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from features.agent import orchestrate, run_command
from features.agent_format import collect_node_ids
from features.agent_tools import agent_options
from features.eval_questions import FRESH, FRESH2, HELDOUT, QUESTIONS, STANDARD2
from features.eval_report import print_row, print_summary, save_report
from features.llm import external_llm_error, make_llm
from lib.config import db_path, env, load_workflows
from lib.db import key_to_id


class UsageLLM:
    """LLM の使用量を記録するだけの包み。"""

    def __init__(self, inner, usages: list):
        self.inner, self.usages = inner, usages

    def complete(self, messages, tools):
        result = self.inner.complete(messages, tools)
        self.usages.append(result.get("usage"))
        return result

    def close(self):
        if hasattr(self.inner, "close"):
            self.inner.close()


# ---------- 全体の流れ ----------
def run(user: str = "suzuki", workflow: str = "explain_decision", db=None, out=None,
        trace: bool = False, commit: str = "unknown", limit: int | None = None,
        question_set: str = "standard") -> int:
    db = Path(db or db_path())
    if not db.exists():
        print(f"DB がありません: {db}。先に labgraph.py seed を実行してください。", file=sys.stderr)
        return 1
    if workflow not in load_workflows():
        print(f"ワークフローがありません: {workflow}", file=sys.stderr)
        return 1
    if limit is not None and limit < 1:
        print("--limit は1以上で指定してください", file=sys.stderr)
        return 1
    mode = env("LLM_MODE", "mock")
    print(f"LLM_MODE={mode} / user={user} / workflow={workflow}")
    policy_error = external_llm_error()
    if policy_error:
        print(policy_error, file=sys.stderr)
        return 1
    if mode == "mock":
        print("注意: モックの数値は LLM の性能ではありません(配管の確認)。")

    question_sets = {"standard": QUESTIONS, "standard2": STANDARD2,
                     "heldout": HELDOUT, "fresh": FRESH, "fresh2": FRESH2}
    if question_set not in question_sets:
        print(f"評価セットがありません: {question_set}", file=sys.stderr)
        return 1
    selected = question_sets[question_set]
    questions = selected[:limit] if limit is not None else selected
    mapping = key_to_id(db)
    rows = []
    for number, item in enumerate(questions, 1):
        row = evaluate_question(user, workflow, item, db, mapping, trace)
        print_row(number, row, item)
        rows.append(row)
    summary = summarize_scores([row["score"] for row in rows])
    print_summary(summary, questions)

    header = {"agent_options": agent_options(), "timestamp": datetime.now(timezone.utc).isoformat(),
              "llm_mode": mode, "llm_model": env("LLM_MODEL", "local-model"),
              "user": user, "workflow": workflow}
    header["question_set"] = question_set
    if trace:
        header["git_commit"] = commit
    else:
        header["mock_notice"] = "モックの数値は LLM の性能ではなく、ツール接続と採点処理の確認値です。" if mode == "mock" else None
    report = {**header, "question_count": len(questions),
              "questions": [row["record"] for row in rows], "summary": summary}
    prefix = "trace-eval" if trace else "eval"
    path = Path(out) if out else db.parent / f"{prefix}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    save_report(path, report)
    return 1 if summary["errors"] else 0


# ---------- 1問ぶん ----------
def evaluate_question(user, workflow, item, db, mapping, trace: bool) -> dict:
    """戻り値: {"score": 採点, "record": 保存する内容}"""
    log = {"tool_results": [], "llm_usage": []} if trace else None
    result, elapsed = ask(user, workflow, item["q"], db, log)
    score = score_result(result, item, mapping)
    score.update(elapsed_seconds=elapsed, tools=result.get("tools", []))
    record = {"question": item["q"], "recall": score["recall"], "missing_ids": score["missing_ids"],
              "unverified": score["unverified"], "elapsed_seconds": elapsed, "error": score["error"]}
    if trace:
        record.update(
            expected_ids=[mapping[key] for key in item["expect"]],
            tool_calls=[{"name": t.get("name"), "arguments": _json_or_text(t.get("arguments")),
                         "prefetch": bool(t.get("prefetch"))}
                        for t in score["tools"]],
            answer=result.get("answer"), citations=result.get("citations", []), **log,
            no_record_ok=score["no_record_ok"], recall_included=score["recall_included"],
            wrong_citation_count=score["wrong_citation_count"])
    else:
        record.update(tools=[t.get("name") for t in score["tools"]], llm_calls=result.get("llm_calls", 0),
                      prefetch=any(t.get("prefetch") for t in score["tools"]))
    return {"score": score, "record": record}


def ask(user: str, workflow: str, question: str, db: Path, log: dict | None = None) -> tuple[dict, float]:
    """AI に1問聞き、(結果, 秒) を返す。log を渡すとツールの入出力と使用量を追記する。"""
    def call(command, who, params):
        result = run_command(command, who, params, db)
        if log is not None:
            log["tool_results"].append(describe_call(command, params, result))
        return result

    llm = None
    start = time.monotonic()
    try:
        llm = make_llm()
        if log is not None:
            llm = UsageLLM(llm, log["llm_usage"])
        result = orchestrate(user, load_workflows()[workflow], question, llm, call)
    except Exception as exc:
        result = {"error": f"{type(exc).__name__}: {exc}"}
    finally:
        if hasattr(llm, "close"):
            llm.close()
    return result, time.monotonic() - start


def describe_call(command: str, params: dict, result) -> dict:
    returned = set()
    collect_node_ids(result, returned)
    entry = {"script": command, "arguments": params, "returned_ids": sorted(returned)}
    if command == "search" and isinstance(result, list):
        entry["result_count"] = len(result)
    if isinstance(result, dict) and "error" in result:
        entry["error"] = result["error"]
    return entry


def _json_or_text(value):
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return value


# ---------- 採点 ----------
def score_result(result: dict, item: dict, mapping: dict) -> dict:
    """1問を採点する。"""
    if "error" in result:
        return {"recall": 0.0, "missing_ids": [], "unverified": [],
                "error": result["error"], "no_record_ok": False,
                "recall_included": not item.get("no_record"),
                "wrong_citation_count": 0}
    citations = set(result.get("citations", []))
    unverified = sorted(result.get("unverified", []))
    if item.get("no_record"):
        ok = "記録が見つかりません" in result.get("answer", "") and not citations
        return {"recall": 1.0 if ok else 0.0, "missing_ids": [],
                "unverified": unverified, "error": None,
                "no_record_ok": ok, "recall_included": False,
                "wrong_citation_count": len(unverified)}
    expect = {mapping[k] for k in item["expect"]}
    missing = sorted(expect - citations)
    return {"recall": len(expect & citations) / len(expect),
            "missing_ids": missing, "unverified": unverified, "error": None,
            "no_record_ok": False, "recall_included": True,
            "wrong_citation_count": len(unverified)}


def summarize_scores(scores: list[dict]) -> dict:
    """score_result の一覧を集計する。"""
    recalls = [s["recall"] for s in scores if s["recall_included"]]
    times = [s["elapsed_seconds"] for s in scores]
    return {"recall_mean": sum(recalls) / len(recalls) if recalls else 0.0,
            "wrong_citation_count": sum(s["wrong_citation_count"] for s in scores),
            "no_record_ok": sum(bool(s["no_record_ok"]) for s in scores),
            "tool_call_question_count": sum(any(not t.get("prefetch") for t in s.get("tools", []))
                                             for s in scores),
            "response_seconds_mean": sum(times) / len(times) if times else 0.0,
            "response_seconds_total": sum(times),
            "errors": sum(bool(s["error"]) for s in scores)}
