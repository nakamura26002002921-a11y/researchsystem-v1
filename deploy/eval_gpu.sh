#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_dir"
sets="standard standard2 heldout fresh"
prefetches="off on"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --sets) sets=$2; shift 2 ;;
    --prefetch) prefetches=$2; shift 2 ;;
    *) echo "使い方: sh deploy/eval_gpu.sh [--sets 'standard heldout'] [--prefetch 'off on']" >&2; exit 2 ;;
  esac
done

free_mib=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | awk 'NR == 1 {print $1}')
case "$free_mib" in
  ''|*[!0-9]*) echo "GPU空き容量を読めません" >&2; exit 1 ;;
esac
if [ "$free_mib" -lt 6000 ]; then
  echo "GPU空き容量が不足しています: ${free_mib} MiB" >&2
  exit 1
fi
compute_apps=$(nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader)
if [ -n "$(printf '%s' "$compute_apps" | tr -d '[:space:]')" ]; then
  echo "他の計算プロセスがあるため開始しません:" >&2
  printf '%s\n' "$compute_apps" >&2
  exit 1
fi

cleanup() {
  code=$1
  trap - EXIT INT TERM
  docker compose stop ollama || code=1
  docker compose up -d app || code=1
  docker compose exec -T app python deploy/smoke.py || code=1
  exit "$code"
}
trap 'cleanup $?' EXIT
trap 'exit 130' INT TERM

docker compose --profile ollama up -d ollama
if ! docker compose exec -T ollama ollama list | grep -q 'qwen2.5:7b'; then
  echo 'qwen2.5:7b がOllamaにありません' >&2
  exit 1
fi

for prefetch in $prefetches; do
  case "$prefetch" in on|off) ;; *) echo "事前実行条件が不正です: $prefetch" >&2; exit 2 ;; esac
  for question_set in $sets; do
    case "$question_set" in standard|standard2|heldout|fresh) ;; *)
      echo "評価セットが不正です: $question_set" >&2; exit 2 ;;
    esac
    LLM_MODE=openai LLM_BASE_URL=http://ollama:11434/v1 LLM_MODEL=qwen2.5:7b \
    LABGRAPH_AGENT_PREFETCH="$prefetch" docker compose --profile ollama up -d --build app
    commit_id=$(git rev-parse --short HEAD)
    output="/app/data/trace-eval-${prefetch}-${question_set}.json"
    docker compose exec -T app python labgraph.py eval --user suzuki --set "$question_set" \
      --trace --commit "$commit_id" --out "$output"
    docker compose cp "app:$output" "./trace-eval-${prefetch}-${question_set}.json"
  done
done

echo '評価結果まとめ'
printf '%-10s %-10s %-8s %-8s %-8s %-8s %-8s\n' 条件 セット 再現率 誤引用 記録なし 自力tool 平均秒
for prefetch in $prefetches; do
  for question_set in $sets; do
    file="trace-eval-${prefetch}-${question_set}.json"
    jq -r --arg condition "$prefetch" --arg set "$question_set" \
      '[$condition, $set, (.summary.recall_mean|tostring), (.summary.wrong_citation_count|tostring),
        (.summary.no_record_ok|tostring), (.summary.tool_call_question_count|tostring),
        (.summary.response_seconds_mean|tostring)] | @tsv' "$file"
  done
done
