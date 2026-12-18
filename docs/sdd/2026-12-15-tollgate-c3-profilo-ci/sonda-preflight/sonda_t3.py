#!/usr/bin/env python3
"""Sonda pre-flight di C3, decisioni 8 e 19: le asserzioni del Task 3 sulla copia simulata.

Uso: sonda_t3.py <copia>   (la copia deve stare sotto /tmp/tollgate-scan-)
"""
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
if not str(root).startswith("/tmp/tollgate-scan-"):
    sys.exit("rifiuto: la copia non sta sotto /tmp/tollgate-scan-")
sys.path.insert(0, str(root / "bin"))
sys.path.insert(0, str(root))
from tollgate_analysis import bash  # noqa: E402
from tollgate_core import VERSION, config  # noqa: E402
from tests.test_bash import one  # noqa: E402

CFG = bash.EffectsCfg(commands=[], project_scripts=[], allow=[])
print("VERSION:", VERSION, "| ci_globs predefinito:", config.DEFAULTS["test_guard"]["ci_globs"])
WRITES = ["gh run rerun 1", "gh run cancel 1", "gh run delete 1", "gh workflow enable ci.yml",
          "gh workflow disable ci.yml", "gh variable set X --body PROVA-123", "gh variable delete X",
          "gh cache delete K"]
READS = ["gh run list", "gh run view 1", "gh variable list", "gh cache list",
         "gh workflow view ci.yml"]
ALTRE = ["gh run watch 1", "gh run download 1", "gh workflow list", "gh variable get X",
         "gh pr list", "gh workflow run ci.yml"]
GLAB = ["glab ci run", "glab ci list", "glab variable set X 1", "npx glab ci run",
        "/usr/bin/glab ci run", "env glab ci run"]
bad = 0
for group, want in ((WRITES, "gh in scrittura"), (READS, None)):
    for text in group:
        for form in (text, text.replace("gh ", "gh -R o/r ", 1)):
            got = bash.effect_reason(one(form), CFG)
            ok = got == want
            bad += not ok
            print(f"{'ok ' if ok else 'NO '} effect_reason {form!r}: {got!r}")
for text in ALTRE + GLAB:
    print(f"    effect_reason {text!r}: {bash.effect_reason(one(text), CFG)!r}")
for text in WRITES + READS:
    for form in (text + " '", text.replace("gh ", "gh -R o/r ", 1) + " '"):
        got = bash.text_effect(form)
        want = "gh in scrittura" if text in WRITES else None
        ok = got == want
        bad += not ok
        print(f"{'ok ' if ok else 'NO '} text_effect {form!r}: {got!r}")
for text in GLAB[:3]:
    print(f"    text_effect {text + chr(32) + chr(39)!r}: {bash.text_effect(text + chr(32) + chr(39))!r}")
print("differenze dalle attese del Task 3:", bad)
