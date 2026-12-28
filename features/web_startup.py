"""Web サーバー起動前の設定確認。問題があれば起動を止める。"""
import sys

from features.llm import assert_private_url
from lib.config import SEED_USERS, env


def check_startup() -> None:
    """起動前の確認。パスワードの値は出力しない(変数名だけ示す)。"""
    missing = [f"LABGRAPH_INITIAL_PASSWORD_{n.upper()}" for n in SEED_USERS
               if not env(f"LABGRAPH_INITIAL_PASSWORD_{n.upper()}")]
    if missing:
        sys.exit("初期パスワードが未設定のため起動しません: " + ", ".join(missing))
    if env("LLM_MODE", "mock") == "openai":
        try:
            assert_private_url(env("LLM_BASE_URL", "http://127.0.0.1:8000/v1"))
        except ValueError as exc:
            sys.exit(str(exc))
    if env("LABGRAPH_AGENT_MAX_SENSITIVITY", "internal") == "restricted":
        print("警告: LABGRAPH_AGENT_MAX_SENSITIVITY=restricted です。エージェント経路で restricted の記録を返せます。",
              file=sys.stderr)
