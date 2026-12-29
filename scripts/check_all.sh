#!/usr/bin/env bash
# Полная проверка репозитория перед слиянием. CI в репозитории нет — это и есть «CI»:
# запускай руками или включи хук: git config core.hooksPath .githooks
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
hr() { printf '\n== %s\n' "$1"; }

hr "registry: unittest"
(cd registry && python3 -m unittest discover -s tests -t . 2>&1 | tail -1)
hr "tools/grace7: unittest"
(cd tools/grace7 && python3 -m unittest discover -s tests -t . 2>&1 | tail -1)
hr "tools/workplan: unittest"
(cd tools/workplan && python3 -m unittest discover -s tests -t . 2>&1 | tail -1)
hr "tools/rubric: unittest"
(cd tools/rubric && python3 -m unittest discover -s tests -t . 2>&1 | tail -1)
hr "experiments: run_all.sh"
bash experiments/run_all.sh > /tmp/vector-grace-run-all.log 2>&1 || { tail -20 /tmp/vector-grace-run-all.log; exit 1; }
echo OK
hr "tools/grace7: строгий линтер на собственном коде"
python3 tools/grace7/grace7.py --root tools/grace7/grace7_lib lint --profile strict | tail -1
hr "tools/grace7: gate на examples/mini (trace и sabotage обязательны)"
G=(python3 tools/grace7/grace7.py --root tools/grace7/examples/mini)
"${G[@]}" agents-md --check > /dev/null
"${G[@]}" brief --log logs/run.jsonl --check > /dev/null
"${G[@]}" gate --log logs/run.jsonl --require trace,sabotage \
  --scenario "python3 $ROOT/tools/grace7/examples/run_mini.py {root}" | tail -1
hr "tools/grace7: база лога — висячих ссылок и пропусков нет"
for q in dangling-refs seq-gaps; do
  [ "$("${G[@]}" --json db --log logs/run.jsonl --query "$q")" = "[]" ] || { echo "$q: есть строки"; exit 1; }
done
echo OK
hr "tools/grace7: обработчик без ошибок — прогон зелёный, тренд за полгода красный"
BL=(python3 tools/grace7/grace7.py --root tools/grace7/examples/backlog)
TD="$(mktemp -d)"; trap 'rm -rf "$TD"' EXIT
python3 tools/grace7/examples/run_backlog.py 1 "$TD/day.jsonl"
python3 tools/grace7/examples/run_backlog.py 180 "$TD/half-year.jsonl"
"${BL[@]}" agents-md --check > /dev/null
"${BL[@]}" lint --profile strict > /dev/null
"${BL[@]}" trace --log "$TD/day.jsonl" > /dev/null
"${BL[@]}" trend --log "$TD/day.jsonl" > /dev/null
rc=0; "${BL[@]}" trend --log "$TD/half-year.jsonl" > "$TD/out" || rc=$?
{ [ "$rc" = 1 ] && grep -q trend_over "$TD/out"; } || { echo "ожидался блок trend_over"; exit 1; }
"${BL[@]}" rollup --log "$TD/half-year.jsonl" --before 2026-11-01 --dir "$TD/archive" > /dev/null
"${BL[@]}" trend --archive "$TD/archive/rollup.jsonl" --log "$TD/half-year.jsonl" > "$TD/out2" || true
cmp "$TD/out" "$TD/out2"  # архив не меняет ответа
echo OK
hr "tools/grace7: ETL — ошибок в логе нет, сверка фаз красная"
ET=(python3 tools/grace7/grace7.py --root tools/grace7/examples/etl)
"${ET[@]}" lint --profile strict > /dev/null
"${ET[@]}" agents-md --check > /dev/null
"${ET[@]}" passport > /dev/null
"${ET[@]}" claims --strict > /dev/null
python3 tools/grace7/examples/etl/tests/test_lost.py > "$TD/out" 2>&1 || { cat "$TD/out"; exit 1; }
python3 tools/grace7/examples/run_etl.py "$TD/etl"
rc=0; "${ET[@]}" trace --log "$TD/etl/run.jsonl" > "$TD/out" || rc=$?
{ [ "$rc" = 1 ] && grep -q claim_open "$TD/out"; } || { echo "ожидалось незакрытое утверждение"; exit 1; }
python3 tools/grace7/examples/run_etl.py "$TD/etl" --healthy
"${ET[@]}" trace --log "$TD/etl/run.jsonl" > /dev/null
echo OK
hr "tools/grace7: приёмка — без ответов человека выпускать нельзя"
cp -r tools/grace7/examples/mini "$TD/mini"
AC=(python3 tools/grace7/grace7.py --root "$TD/mini")
"${AC[@]}" acceptance-sheet --log logs/run.jsonl --build check > /dev/null
rc=0; "${AC[@]}" acceptance-check docs/acceptance/check.md --log logs/run.jsonl > "$TD/out" || rc=$?
{ [ "$rc" = 1 ] && grep -q "проверено: да" "$TD/out" && grep -q "можно выпускать: нет" "$TD/out"; } || { echo "ожидалось: проверено, но не принято"; exit 1; }
echo OK
hr "tools/workplan: пакеты работ на examples/mini"
WP=(python3 tools/workplan/workplan.py --root tools/grace7/examples/mini)
"${WP[@]}" lint | tail -1
"${WP[@]}" progress --log logs/run.jsonl | tail -1
"${WP[@]}" fact | tail -1
"${WP[@]}" schedule --log logs/run.jsonl | tail -1
hr "tools/workplan: график examples/swarm не устарел"
python3 tools/workplan/workplan.py --root tools/workplan/examples/swarm schedule --md docs/schedule.md --check | tail -1
find . -name __pycache__ -prune -exec rm -rf {} +
hr "всё зелёное"
