#!/usr/bin/env python3
"""Sonda pre-flight di C3, decisione 4: la deriva (`_drift`) con le negazioni, sulla copia simulata.

Uso: sonda_deriva.py <copia>   (la copia deve stare sotto /tmp/tollgate-scan-)
"""
import shutil
import sys
import tempfile
from pathlib import Path

copy = Path(sys.argv[1]).resolve()
if not str(copy).startswith("/tmp/tollgate-scan-"):
    sys.exit("rifiuto: la copia non sta sotto /tmp/tollgate-scan-")
sys.path.insert(0, str(copy / "bin"))
from tollgate_core import config, fragments  # noqa: E402
from tollgate_flow import init  # noqa: E402

tmp = tempfile.TemporaryDirectory(prefix="tollgate-sonda-")
root = Path(tmp.name)
(root / "templates" / "profiles").mkdir(parents=True)
(root / "agents").mkdir()
for fr in fragments.load(copy):
    if fr.area != "ci":
        continue
    shutil.copy(fr.source, root / "templates" / "profiles" / fr.source.name)
    skill = root / "skills" / f"rules-{fr.area}"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\napproved: 2026-11-01\n---\nR-CI-01 [blocca] x\n", encoding="utf-8")
    for key in ("agent", "reviewer", "final_specialist"):
        if (value := fr.profile.get(key)):
            (root / "agents" / f"{value.partition(':')[2]}.md").write_text("---\nname: a\n---\n",
                                                                         encoding="utf-8")
base = (copy / "templates" / "tollgate.toml").read_text(encoding="utf-8").replace("__MODE__", "detect")
WF = ".github/workflows/ci.yml"


def show(label, files, text):
    got = init.profile_blocks({f: 10 for f in files}, text, root)
    print(f"== {label}")
    print("   testo proposto:", repr(got.text[:60]) if got.text else "(vuoto)")
    for line in got.lines:
        print("   riga:", line)
    return got


first = show("1. prima proposta su un workflow", [WF], base)
cfg = config.load_config_text(base + first.text)
print("   il tollgate.toml con le negazioni si carica: paths =", cfg.profiles["ci"]["paths"])
show("2. seconda corsa sul blocco proposto (attesa: nessuna riga, nessun testo)", [WF], base + first.text)
show("3. seconda corsa con un'azione nuova nell'albero", [WF, ".github/actions/setup/action.yml"],
     base + first.text)
hand = first.text.replace('"!.github/workflows/tollgate-*.yml"', "").replace(", ]", "]")
print("   blocco a mano senza negazione:", [ln for ln in hand.splitlines() if ln.startswith("paths")])
show("4. blocco senza la negazione (attesa: riga «aggiungi in coda»)", [WF], base + hand)
sc = first.text.replace('".github/workflows/**"', '"scripts/ci/**"').replace(
    ', "!.github/workflows/tollgate-*.yml"', "")
print("   blocco con scripts/ci:", [ln for ln in sc.splitlines() if ln.startswith("paths")])
show("5. blocco scripts/ci e workflow nuovo", [WF, "scripts/ci/a.sh"], base + sc)
show("6. solo file di tollgate, nessun blocco", [".github/workflows/tollgate-run.yml",
                                                ".github/tollgate/VERSION", "tollgate.toml"], base)
