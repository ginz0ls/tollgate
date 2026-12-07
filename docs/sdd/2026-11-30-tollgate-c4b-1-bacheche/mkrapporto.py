"""(C4b-1) Compone W/rapporto-merge.md: testo fisso scritto dal controller, più un elemento per ogni Ruling del
ledger e uno per ogni riga di triage «rinviato». Uso: mkrapporto.py W <commit> <test>"""
import re, sys, pathlib
W = pathlib.Path(sys.argv[1]); commits, tests = sys.argv[2], sys.argv[3]
ledger = (W / "progress.md").read_text().split("\n")
rulings = []
for line in ledger:
    if line.startswith("Rapporto del merge: consegnato"):
        break
    if line.startswith("Ruling:"):
        rulings.append(line[len("Ruling:"):].strip())
def bullet(r):
    parts = [p.strip() for p in r.split(" — ")]
    costo = parts[-1] if len(parts) >= 2 else "non scritto"
    costo = re.sub(r"^costo( se sbagliata)?:\s*", "", costo)
    if len(parts) >= 4:
        cosa = parts[0] + ": " + parts[1]
        perche = " — ".join(parts[2:-1])
    else:
        cosa = parts[0]
        perche = " — ".join(parts[1:-1]) if len(parts) >= 3 else ""
    out = "- " + cosa.rstrip(".") + "."
    if perche:
        out += " Perché: " + perche.rstrip(".") + "."
    out += " Costo se sbagliata: " + costo.rstrip(".") + "."
    return out
rinv = []
for l in (W / "final-review.md").read_text().split("\n"):
    if re.match(r"^\| *\d+ *\|", l):
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if c[-1].lower().startswith("rinviato"):
            rinv.append("- (Task " + c[1] + ") " + c[2].rstrip(".") + ". Motivo: " + c[3].rstrip(".") + ".")
fixed = (W / "rapporto-testo.md").read_text()
fixed = fixed.replace("{COMMITS}", commits).replace("{TESTS}", tests).replace("{NRULING}", str(len(rulings)))
fixed = fixed.replace("{DECISIONI}", "\n".join(bullet(r) for r in rulings))
fixed = fixed.replace("{RINVIATI}", "\n".join(rinv) if rinv else "Nessuno.").replace("{NRINV}", str(len(rinv)))
(W / "rapporto-merge.md").write_text(fixed.rstrip() + "\n")
print(len(rulings), "ruling,", len(rinv), "rinviati")
