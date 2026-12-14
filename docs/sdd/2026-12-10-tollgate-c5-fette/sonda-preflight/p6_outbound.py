"""Sonda P6 (scan pre-flight C5): il filtro `outbound` sui payload che il piano prevede per le fette (decisione 5) e
la chiave della voce. Pura: nessuno stato, nessuna rete. Dalla radice di una COPIA, con `PYTHONPATH=bin`."""
import os
import sys

assert os.getcwd().startswith("/tmp/tollgate-scan-"), "solo sulla copia temporanea"
sys.path.insert(0, "bin")
from tollgate_analysis import outbound, specdoc  # noqa: E402
from tollgate_core import ghqueue  # noqa: E402

F = outbound.Forbidden(home="/home/finto", host="macchina-finta", user="finto")
REPO = "github.com/prova/flow"


def show(label, kind, payload):
    clean = outbound.normalize(kind, payload)
    problems = [(p.field, p.code) for p in outbound.check(kind, clean, F)]
    print(f"{label}: problemi={problems} cambiato_da_normalize={clean != payload}")
    return clean


body = "Fetta 1 di 3 del lavoro #7.\ntollgate: fetta 1/3 di #7"
clean = show("issue, titolo semplice", "issue", {"title": "A (fetta 1/3)", "body": body, "slot": "fetta 1"})
print("  chiave:", ghqueue.item_key("issue", REPO, 7, clean))
print("  corpo dopo normalize uguale:", clean["body"] == body)
show("issue, ripiego", "issue", {"title": "Fetta 2 di 3", "body": body, "slot": "fetta 2"})
show("issue, titolo con percorso di casa", "issue", {"title": "Sposta /home/finto/x (fetta 2/3)", "body": body, "slot": "fetta 2"})
show("issue, titolo con @menzione", "issue", {"title": "Chiedi a @qualcuno (fetta 2/3)", "body": body, "slot": "fetta 2"})
show("issue, titolo con //TODO", "issue", {"title": "Togli i //TODO (fetta 2/3)", "body": body, "slot": "fetta 2"})
show("issue, titolo di 256 caratteri", "issue", {"title": "T" * 244 + " (fetta 1/3)", "body": body, "slot": "fetta 1"})
show("issue, titolo di 257 caratteri", "issue", {"title": "T" * 245 + " (fetta 1/3)", "body": body, "slot": "fetta 1"})
show("issue, titolo con un a capo", "issue", {"title": "A\nB (fetta 1/3)", "body": body, "slot": "fetta 1"})
show("issue, titolo vuoto", "issue", {"title": "", "body": body, "slot": "fetta 1"})
show("sub_issue", "sub_issue", {"parent": 7, "child": 11})
show("blocked_by", "blocked_by", {"issue": 13, "blocking": 12})
show("sub_issue con un testo", "sub_issue", {"parent": 7, "child": "11"})
# la sezione delle fette oggi: numerazione pigra e voci non in ordine
text = "## Fette previste\n\n1. A\n1. B (dopo 1)\n3. C\n- nota\n10. D\n"
print("slice_titles oggi:", specdoc.slice_titles(text), "slices:", specdoc.slices(text))
print("voce con tabulazione:", specdoc.slice_titles("## Fette previste\n1.\tA\n"))
print("voce rientrata:", specdoc.slice_titles("## Fette previste\n  1. A\n1. B\n"))
