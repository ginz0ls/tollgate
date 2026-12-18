#!/usr/bin/env python3
"""Sonda della decisione 5 di C3: i 42 casi K, le righe P36, S25, S44 (e Q18, P16), caso per caso.

Uso: python3 -B sonda_k.py <copia già simulata, con templates/profiles/ci.toml>
La copia deve stare sotto /tmp/tollgate-scan-…; la radice del plugin della sonda è una cartella
temporanea con i sette frammenti veri della copia e una skill finta approvata per ciascuno.
"""
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True
copy = Path(sys.argv[1]).resolve()
assert str(copy).startswith("/tmp/tollgate-scan-"), "solo su una copia sotto /tmp/tollgate-scan-…"
sys.path.insert(0, str(copy / "bin"))
from tollgate_analysis import profiles  # noqa: E402
from tollgate_core import fragments  # noqa: E402
from tollgate_flow import init  # noqa: E402

A, B, C, D, F, I, S = "ai", "backend", "ci", "database", "frontend", "infra", "security"
WF, AC, SC = ".github/workflows/**", ".github/actions/**", "scripts/ci/**"
NW, NA = "!.github/workflows/tollgate-*.yml", "!.github/actions/tollgate-*/**"
W = ".github/workflows/"
# (caso, file, detected, proposta in ordine, runtime, attivi)
CASES = [
 ("K1", [W + "ci.yml"], {}, {C: [WF, NW]}, {W + "ci.yml": C}, {}),
 ("K2", [W + "ci.yml", W + "tollgate-guard.yml"], {}, {C: [WF, NW]},
  {W + "ci.yml": C, W + "tollgate-guard.yml": C}, {W + "tollgate-guard.yml": []}),
 ("K3", [W + "tollgate-guard.yml", W + "tollgate-run.yml"], {}, {},
  {W + "tollgate-guard.yml": None, W + "tollgate-run.yml": None}, {}),
 ("K4", [W + "tollgate-extra.yaml"], {}, {C: [WF, NW]}, {W + "tollgate-extra.yaml": C}, {}),
 ("K5", [".github/actions/setup/action.yml"], {}, {C: [AC, NA]},
  {".github/actions/setup/action.yml": C}, {}),
 ("K6", [".github/actions/tollgate-x/action.yml"], {}, {},
  {".github/actions/tollgate-x/action.yml": None}, {}),
 ("K7", [".github/actions/build/action.yml", ".github/actions/build/Dockerfile"], {}, {C: [AC, NA]},
  {".github/actions/build/action.yml": C, ".github/actions/build/Dockerfile": C},
  {".github/actions/build/Dockerfile": [C]}),
 ("K8", [".gitlab-ci.yml"], {}, {C: ["/.gitlab-ci.yml"]}, {".gitlab-ci.yml": C}, {}),
 ("K9", ["services/api/.gitlab-ci.yml"], {}, {C: ["services/api/.gitlab-ci.yml"]},
  {"services/api/.gitlab-ci.yml": C}, {}),
 ("K10", ["scripts/ci/deploy.sh"], {}, {C: [SC]}, {"scripts/ci/deploy.sh": C}, {}),
 ("K11", ["scripts/build.sh"], {}, {}, {"scripts/build.sh": None}, {}),
 ("K12", ["scripts/ci/routes/x.ts"], {}, {C: [SC], B: ["scripts/ci/routes/**"]},
  {"scripts/ci/routes/x.ts": B}, {"scripts/ci/routes/x.ts": [B, C]}),
 ("K13", ["scripts/ci/review.py"], {A: ["scripts/ci/review.py"]},
  {C: [SC], A: ["scripts/ci/review.py"]}, {"scripts/ci/review.py": A},
  {"scripts/ci/review.py": [A, C]}),
 ("K14", ["scripts/ci/seed.sql"], {}, {C: [SC], D: ["**/*.sql"]}, {"scripts/ci/seed.sql": C},
  {"scripts/ci/seed.sql": [C, D]}),
 ("K15", ["scripts/ci/security/scan.sh"], {}, {C: [SC], S: ["scripts/ci/security/**"]},
  {"scripts/ci/security/scan.sh": S}, {"scripts/ci/security/scan.sh": [C, S]}),
 ("K16", [W + "README.md"], {}, {}, {W + "README.md": None}, {}),
 ("K17", [W + "ci.yml", W + "README.md"], {}, {C: [WF, NW]},
  {W + "ci.yml": C, W + "README.md": C}, {}),
 ("K18", [".github/dependabot.yml", ".github/CODEOWNERS", ".github/ISSUE_TEMPLATE/bug.md"], {}, {},
  {".github/dependabot.yml": None, ".github/CODEOWNERS": None,
   ".github/ISSUE_TEMPLATE/bug.md": None}, {}),
 ("K19", [".github/tollgate/bin/x.py", ".claude/workflows/x.yml",
          "docs/superpowers/tollgate-init/files/.github/workflows/ci.yml"], {}, {},
  {".github/tollgate/bin/x.py": None, ".claude/workflows/x.yml": None,
   "docs/superpowers/tollgate-init/files/.github/workflows/ci.yml": None}, {}),
 ("K20", ["apps/web/.github/workflows/ci.yml"], {}, {}, {"apps/web/.github/workflows/ci.yml": None}, {}),
 ("K21", ["infra/ci/pipeline.yml", W + "deploy.yml"], {}, {I: ["/infra/**"], C: [WF, NW]},
  {"infra/ci/pipeline.yml": I, W + "deploy.yml": C}, {}),
 ("K22", ["src/ci/x.py", "ci/build.sh", ".gitlab/ci/build.yml"], {}, {},
  {"src/ci/x.py": None, "ci/build.sh": None, ".gitlab/ci/build.yml": None}, {}),
 ("K23", [".github/actions/auth/action.yml"], {}, {C: [AC, NA]},
  {".github/actions/auth/action.yml": C}, {}),
 ("K24", [W + "security.yml", "src/auth/x.ts"], {}, {C: [WF, NW], S: ["src/auth/**"]},
  {W + "security.yml": C, "src/auth/x.ts": S}, {}),
 ("K25", ["scripts/ci/middleware.ts"], {}, {C: [SC], S: ["scripts/ci/middleware.ts"]},
  {"scripts/ci/middleware.ts": S}, {"scripts/ci/middleware.ts": [C, S]}),
 ("K26", [".github/actions/ui/index.tsx"], {}, {C: [AC, NA]}, {".github/actions/ui/index.tsx": C}, {}),
 ("K27", ["action.yml", "src/index.js"], {}, {}, {"action.yml": None, "src/index.js": None}, {}),
 ("K28", ["scripts/ci/Dockerfile"], {}, {C: [SC], I: ["scripts/ci/Dockerfile"]},
  {"scripts/ci/Dockerfile": I}, {"scripts/ci/Dockerfile": [C, I]}),
 ("K29", ["scripts/ci/test_build.py"], {}, {C: [SC]}, {"scripts/ci/test_build.py": C}, {}),
 ("K30", ["scripts/ci/agents/run.py"], {}, {C: [SC], A: ["scripts/ci/agents/**"]},
  {"scripts/ci/agents/run.py": A}, {"scripts/ci/agents/run.py": [A, C]}),
 ("K31", ["scripts/ci/api.ts"], {B: ["scripts/ci/api.ts"]}, {C: [SC], B: ["scripts/ci/api.ts"]},
  {"scripts/ci/api.ts": B}, {"scripts/ci/api.ts": [B, C]}),
 ("K32", [W + "ci.yml", W + "sub/notes.yml"], {}, {C: [WF, NW]},
  {W + "ci.yml": C, W + "sub/notes.yml": C}, {}),
 ("K33", ["supabase/functions/ci/index.ts", "scripts/ci/x.sh"], {}, {D: ["/supabase/**"], C: [SC]},
  {"supabase/functions/ci/index.ts": D, "scripts/ci/x.sh": C}, {}),
 ("K34", ["scripts/ci/components/Badge.tsx"], {}, {C: [SC], F: ["scripts/ci/components/**"]},
  {"scripts/ci/components/Badge.tsx": F}, {}),
 ("K35", ["scripts/ci/x.tsx"], {}, {C: [SC], F: ["**/*.tsx"]}, {"scripts/ci/x.tsx": C}, {}),
 ("K40", [W + "ci.yml", W + "actions.lock"], {}, {C: [WF, NW]},
  {W + "ci.yml": C, W + "actions.lock": C}, {}),
 ("K41", ["infra/main.tf", "infra/.gitlab-ci.yml"], {}, {I: ["/infra/**"], C: ["infra/.gitlab-ci.yml"]},
  {"infra/main.tf": I, "infra/.gitlab-ci.yml": C}, {"infra/.gitlab-ci.yml": [C, I]}),
 ("K42", ["src/a.css", W + "x.css"], {}, {F: ["**/*.css"], C: [WF, NW]},
  {"src/a.css": F, W + "x.css": C}, {W + "x.css": [C, F]}),
]
# Righe già scritte: attese NUOVE della decisione 5 (P36, S25, S44) e attese DI OGGI (Q18, P16).
P36 = ["src/main.tsx", "src/a.css", ".claude/skills/x/template.tsx", ".github/tollgate/x.css",
       ".github/actions/a/index.css", "docs/superpowers/tollgate-init/files/x.tsx"]
ROWS = [
 ("P36 (attesa nuova)", P36, {}, {F: ["**/*.css", "**/*.tsx"], C: [AC, NA]},
  {**{f: F for f in P36}, ".github/actions/a/index.css": C}, {}),
 ("S25 (attesa nuova)", [".github/tollgate/bin/auth/x.py", W + "security/a.yml", ".claude/auth/x.md",
                         "src/main.py"], {}, {C: [WF, NW]},
  {".github/tollgate/bin/auth/x.py": None, W + "security/a.yml": C, ".claude/auth/x.md": None,
   "src/main.py": None}, {}),
 ("S44 (attesa nuova)", [W + "security.yml", ".github/security/policy.yml", "src/a.py"], {},
  {S: [".github/security/**"], C: [WF, NW]},
  {".github/security/policy.yml": S, W + "security.yml": C}, {}),
 ("Q18 (attesa di oggi)", [".github/tollgate/x.sql", ".claude/q.sql", "db/a.sql"], {}, {D: ["**/*.sql"]},
  {".github/tollgate/x.sql": D, ".claude/q.sql": D, "db/a.sql": D}, {}),
 ("P16 (attesa di oggi)", [".github/tollgate/x.css", ".claude/x.tsx",
                           "docs/superpowers/tollgate-init/files/x.tsx"], {}, {}, {}, {}),
]

tmp = tempfile.TemporaryDirectory(prefix="tollgate-sonda-")
root = Path(tmp.name)
(root / "templates" / "profiles").mkdir(parents=True)
(root / "agents").mkdir()
for fr in fragments.load(copy):
    shutil.copy(fr.source, root / "templates" / "profiles" / fr.source.name)
    skill = root / "skills" / f"rules-{fr.area}"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        f"---\napproved: 2026-11-01\n---\nR-{fr.area.upper()}-01 [blocca] x\n", encoding="utf-8")
    for key in ("agent", "reviewer", "final_specialist"):
        if (value := fr.profile.get(key)):
            (root / "agents" / f"{value.partition(':')[2]}.md").write_text("---\nname: a\n---\n",
                                                                         encoding="utf-8")
base = (copy / "templates" / "tollgate.toml").read_text(encoding="utf-8").replace("__MODE__", "detect")
print("frammenti:", [f.area for f in fragments.load_approved(root)])
ci = next(f for f in fragments.load(root) if f.area == C)
print("ci:", [p.kind + ":" + p.name for p in ci.patterns], "allow", ci.allow_prefixes,
      "keep_paths", ci.keep_paths, "content", len(ci.detect))


def run(files, detected):
    got = init.profile_blocks({f: 10 for f in files}, base, root, detected=detected or None)
    declared = {k: v for k, v in tomllib.loads(base + got.text).get("profiles", {}).items()
                if isinstance(v, dict)}
    return ({a: p["paths"] for a, p in declared.items()},
            {f: profiles.vertical_for(f, declared) for f in files},
            {f: sorted(profiles.active_profiles([f], declared, [])) for f in files}, declared, got)


def report(cases, label):
    bad = []
    for name, files, detected, proposal, runtime, active in cases:
        got_p, got_r, got_a, declared, _ = run(files, detected)
        diffs = []
        if got_p != proposal:          # confronto esatto, ordine dei percorsi compreso
            diffs.append(f"Proposta: attesa {proposal}, ottenuta {got_p}")
        for f, area in runtime.items():
            if got_r[f] != area:
                diffs.append(f"Runtime: {f} atteso {area}, ottenuto {got_r[f]}")
        for f, names in active.items():
            if got_a[f] != sorted(names):
                diffs.append(f"Attivi: {f} attesi {sorted(names)}, ottenuti {got_a[f]}")
        if C in declared and declared[C].get("final_specialist") != "tollgate:final-security":
            diffs.append("ci proposto senza final_specialist")
        if C in declared and declared[C].get("min_level") != "L2":
            diffs.append("ci proposto senza min_level L2")
        if diffs:
            bad.append(name)
            print(f"{name}: DIVERSO — " + "; ".join(diffs))
        else:
            print(f"{name}: come in tabella — proposta {got_p}; runtime {got_r}; attivi {got_a}")
    print(f"== {label}: {len(cases) - len(bad)} su {len(cases)}" + (f"; diversi: {bad}" if bad else ""))
    return bad


bad = report(CASES, "K1-K35, K40-K42")
hand = {C: {"paths": [WF, AC]}, I: {"paths": ["**/*.yml"]}}
manual = [("K36", W + "tollgate-guard.yml", C, [C, I]),
          ("K37", ".github/actions/tollgate-x/action.yml", C, [C, I]),
          ("K38", W + "deploy.yml", C, [C, I]), ("K39", "tollgate.toml", None, [])]
for name, f, want_r, want_a in manual:
    r, a = profiles.vertical_for(f, hand), sorted(profiles.active_profiles([f], hand, []))
    same = r == want_r and a == want_a
    if not same:
        bad.append(name)
    print(f"{name} (blocchi a mano, solo runtime): {f} → {r}; attivi {a}: "
          + ("come in tabella" if same else f"DIVERSO (attesi {want_r}, {want_a})"))
# La frase sotto la tabella: con il blocco proposto nessun profilo attivo sui file di tollgate.
_, _, _, declared, _ = run([W + "ci.yml", ".github/actions/setup/action.yml", "scripts/ci/a.sh"], {})
print("blocco proposto con workflow, azioni e scripts/ci:", declared[C]["paths"])
tg = [W + "tollgate-guard.yml", W + "tollgate-run.yml", ".github/actions/tollgate-x/action.yml",
      ".github/tollgate/VERSION", "tollgate.toml"]
act = {f: profiles.active_profiles([f], declared, []) for f in tg}
print("attivi sui file di tollgate con il blocco proposto:", act,
      "→", "tutti vuoti" if not any(act.values()) else "NON VUOTI")
print("attivi sull'insieme del PR di init --update:", profiles.active_profiles(tg, declared, []))
rows_bad = report(ROWS, "righe già scritte (P36, S25, S44 nuove; Q18, P16 di oggi)")
total = len(CASES) + len(manual)
print(f"ESITO: {total - len(bad)} casi K su {total} come in tabella"
      + (f" (diversi: {bad})" if bad else "")
      + f"; righe P/S/Q: {len(ROWS) - len(rows_bad)} su {len(ROWS)} come attese"
      + (f" (diverse: {rows_bad})" if rows_bad else ""))
tmp.cleanup()
sys.exit(0 if not bad and not rows_bad else 1)
