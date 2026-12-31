cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1
L=../../private/reports/ge; P=../../../.venv/bin/python
while pgrep -f "bash chain2.sh" >/dev/null; do sleep 15; done
$P c3.py && $P gen.py c3.json > $L/c3.log 2>&1
. ./env.sh
$P score.py ge-06-ref-040509 ge-17-ref-040509 > $L/score3.log 2>&1
$P summary.py $(cd ../../private/runs && ls -d ge-*)
