cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1
L=../../private/reports/ge; P=../../../.venv/bin/python
while pgrep -f "bash chain5.sh" >/dev/null; do sleep 15; done
HF_HUB_OFFLINE=1 ../../../envs/chatter/bin/python alt.py chatterbox > $L/chatterbox.log 2>&1
. ./env.sh
$P score.py ge-chatterbox-e03 ge-chatterbox-e05 > $L/score6.log 2>&1
$P summary.py $(cd ../../private/runs && ls -d ge-*) | tee $L/summary.txt
