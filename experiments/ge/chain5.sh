cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1
L=../../private/reports/ge; P=../../../.venv/bin/python; F=../../../envs/f5/bin/python
while pgrep -f "bash chain4.sh" >/dev/null; do sleep 15; done
SETTINGS=s10 $F alt.py f5 > $L/f5b.log 2>&1
SETTINGS=s085 $F alt.py f5 04,05,09 >> $L/f5b.log 2>&1
. ./env.sh
$P score.py ge-f5-s10 ge-f5-s085-ref040509 > $L/score5.log 2>&1
$P summary.py $(cd ../../private/runs && ls -d ge-*) | tee $L/summary.txt
