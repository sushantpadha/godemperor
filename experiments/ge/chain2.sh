cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1
L=../../private/reports/ge; P=../../../.venv/bin/python
$P c2.py && $P gen.py c2.json > $L/c2.log 2>&1
../../../envs/f5/bin/python alt.py f5 > $L/f5.log 2>&1
../../../envs/chatter/bin/python alt.py chatterbox > $L/chatterbox.log 2>&1
. ./env.sh
RUNS="ge-17-base ge-17-xvec ge-17-rep11 ge-06-xvec-rep11-split ge-f5-s085 ge-f5-s07 ge-chatterbox-e03 ge-chatterbox-e05"
$P score.py $RUNS > $L/score2.log 2>&1
$P summary.py $RUNS
