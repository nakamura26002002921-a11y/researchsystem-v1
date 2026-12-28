from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_gpu_script_has_safe_preflight_and_cleanup():
    script = (ROOT / "deploy/eval_gpu.sh").read_text(encoding="utf-8")
    assert "nvidia-smi --query-gpu=memory.free" in script
    assert "nvidia-smi --query-compute-apps" in script
    assert "trap" in script
    assert "docker compose stop ollama" in script
    assert "docker compose up -d app" in script
    assert "deploy/smoke.py" in script
    assert "docker compose down" not in script
    assert "-v" not in script
    assert "LABGRAPH_INITIAL_PASSWORD" not in script
