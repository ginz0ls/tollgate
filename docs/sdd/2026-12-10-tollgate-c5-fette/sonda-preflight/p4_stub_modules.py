"""Sonda P4 (scan pre-flight C5): mette su una COPIA due moduli finti, `tollgate_core/slicing.py` (importa `ghqueue`
e chiama `submit`, importa `specdoc`) e `tollgate_flow/slicegh.py` (importa `gh` e `slicing`), e li fa importare da
`boards`, `snapshot`, `l2acts`, `openpr`, `start`, `adopt`, `board_cli`, per vedere gli strati, i canarini e i test
che scorrono `bin/`. Uso: python3 -B p4_stub_modules.py <radice della copia>."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
assert str(root).startswith("/tmp/tollgate-scan-"), "solo sulla copia temporanea"
(root / "bin/tollgate_core/slicing.py").write_text(
    '"""Finto produttore delle fette (sonda)."""\n'
    "from tollgate_analysis import specdoc\n"
    "from . import boardtoken, db, ghqueue\n\n\n"
    "def plan_slices(conn, state, cfg, work_row, *, now):\n"
    "    return ghqueue.submit(conn, state, cfg, 'issue', work_row['repo_key'], work_row['issue'], {}, "
    "work=work_row['id'], now=now)\n\n\n"
    "def slice_info(conn, work_row):\n"
    "    return None\n")
(root / "bin/tollgate_flow/slicegh.py").write_text(
    '"""Finto riconoscimento delle fette (sonda)."""\n'
    "from tollgate_core import slicing\n\n"
    "from . import gh\n")
for rel, old, new in (
        ("bin/tollgate_core/boards.py", "import ", None),
        ("bin/tollgate_core/snapshot.py", "import ", None)):
    p = root / rel
    text = p.read_text()
    marker = "\nfrom . import "
    assert marker in text, rel
    p.write_text(text.replace(marker, "\nfrom . import slicing  # sonda\nfrom . import ", 1))
for rel in ("bin/tollgate_flow/l2acts.py", "bin/tollgate_flow/openpr.py", "bin/tollgate_flow/start.py",
            "bin/tollgate_flow/adopt.py"):
    p = root / rel
    text = p.read_text()
    marker = "\nfrom tollgate_core import "
    assert marker in text, rel
    p.write_text(text.replace(marker, "\nfrom tollgate_core import slicing  # sonda\nfrom tollgate_core import ", 1))
print("fatto")
