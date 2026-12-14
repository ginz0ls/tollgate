#!/bin/bash
# uso: mkbrief.sh N [par] → scrive W/task-N-brief.md (testo del task + voci di carry + cautele)
set -e
cd "/home/USER/MEGA/BIZ/VIBE/Plugin IT workflow/.claude/worktrees/c5"
W=.superpowers/sdd/2026-12-10-tollgate-c5-piano-a-fette
N=$1
bash /home/USER/.claude/plugins/cache/claude-plugins-official/superpowers/7.0.2/skills/subagent-driven-development/scripts/task-brief docs/superpowers/plans/2026-12-10-tollgate-c5-piano-a-fette.md $N "$W/task-$N-brief.md.tmp" >/dev/null
P="$W/task-$N-brief.md.tmp"
{
  # il task finisce al primo titolo di livello 2 o alla riga "---" (il Task 12 finisce prima di «Copertura»)
  awk 'NR>1 && (/^## / || /^---$/){exit} {print}' "$P"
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
