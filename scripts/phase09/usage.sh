#!/usr/bin/env bash
# Measure one program: usage.sh OUT COMMAND...   Writes seconds, CPU share, peak memory and graphics share, read once a second from /proc.
out=$1; shift; "$@" & p=$!; t0=$(date +%s.%N); cpu=0; gpu=0; mem=0
walk(){ echo $1; for c in $(pgrep -P $1 2>/dev/null); do walk $c; done; }
while kill -0 $p 2>/dev/null; do
  c=0; m=0; g=0
  for q in $(walk $p); do
    s=$(awk '{print $14+$15}' /proc/$q/stat 2>/dev/null); c=$((c+${s:-0}))
    k=$(awk '/VmHWM/{print $2}' /proc/$q/status 2>/dev/null); m=$((m+${k:-0}))
    e=$(cat /proc/$q/fdinfo/* 2>/dev/null | awk '/drm-client-id/{id=$2} /drm-engine-(render|video):/{if(!((id,$1) in s)){s[id,$1]=1; t+=$2}} END{printf "%.0f",t/1e6}'); g=$((g+${e:-0}))
  done
  [ $c -gt $cpu ] && cpu=$c; [ $m -gt $mem ] && mem=$m; [ $g -gt $gpu ] && gpu=$g; sleep 1
done; wait $p; r=$?
awk -v a=$t0 -v b=$(date +%s.%N) -v c=$cpu -v m=$mem -v g=$gpu -v r=$r 'BEGIN{t=b-a; printf "seconds %.0f | cpu %.0f%% of one core | peak memory %.2f GB | graphics busy %.0f%% | exit %d\n",t,c/t,m/1048576,g/t/10,r}' | tee $out
exit $r
