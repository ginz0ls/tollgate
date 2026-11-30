#!/bin/bash
# uso: mkbrief.sh N [par] → scrive W/task-N-brief.md (testo del task + voci di carry + cautele)
set -e
cd "/home/USER/MEGA/BIZ/VIBE/Plugin IT workflow/.claude/worktrees/c4"
W=.superpowers/sdd/2026-11-25-tollgate-c4-ponte-github
N=$1
OUT=$(bash /home/USER/.claude/plugins/cache/claude-plugins-official/superpowers/7.0.0/skills/subagent-driven-development/scripts/task-brief docs/superpowers/plans/2026-11-25-tollgate-c4-ponte-github.md $N "$W/task-$N-brief.md.tmp")
P="$W/task-$N-brief.md.tmp"
{
  # il Task 11 è l'ultimo: taglia alla sezione dopo
  awk '/^## /{exit} {print}' "$P"
  echo
  echo "## Decisioni del controller per questo task (da carry.md, prevalgono sul testo del piano)"
  echo
  awk -v h="## Task $N" '$0==h{f=1;next} /^## /{f=0} f' $W/carry.md
  echo
  awk '/^## Tutti i task/{f=1;next} /^## /{f=0} f' $W/carry.md
  if [ -n "$2" ]; then echo; awk '/^## Revisioni in parallelo/{f=1} f' $W/carry.md; fi
  echo
  cat $W/cautele.md
} > $W/task-$N-brief.md
rm -f "$P"
echo "$W/task-$N-brief.md"
