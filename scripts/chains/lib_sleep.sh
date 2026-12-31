# Sourced by the OpenClaw chains. Turns that were broken off because the Mac slept are asked again (openclaw/lost_turns.py). Needs say() and PY.
lost() { if [ -s "results/$1/log.jsonl" ]; then $PY openclaw/lost_turns.py "$1"; else echo 0; fi; }
ask() {  # ask RUN COMMAND ...: the command that fills the run, repeated until none of its turns was lost
  local run=$1 n; shift
  "$@"; n=$(lost "$run")
  while [ "$n" != 0 ]; do say "$run: $n turns broken off by the Mac's sleep, asked again"; "$@"; n=$(lost "$run"); done
}
