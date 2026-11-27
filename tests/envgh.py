#!/usr/bin/env python3
"""Finto `gh` per i test dell'ambiente del figlio (`tests/test_ghcli.py`): `fakegh` non registra
l'ambiente. Legge la risposta da preparare dal file JSON in $TOLLGATE_ENVGH_SPEC:

  {"log": "<file>", "rc": 0, "stdout": "...", "stderr": "...", "sleep": 0}

A ogni chiamata accoda a `log` una riga JSON con `argv`, `cwd`, i **nomi** delle variabili
d'ambiente impostate (`env`, mai i valori), per `GH_TOKEN` solo l'esito del confronto con il
token dei test (`gh_token`: `absent`, `match` o `other`) e, se c'è `--input <file>`, una copia del
file (`input`) e i suoi permessi (`input_mode`). Poi dorme `sleep` secondi, se il test lo chiede, e
risponde con `stdout`, `stderr` e l'uscita `rc`."""
import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import stat  # noqa: E402
import time  # noqa: E402

EXPECTED_TOKEN = "PROVA-123"


def _token_outcome() -> str:
    if "GH_TOKEN" not in os.environ:
        return "absent"
    return "match" if os.environ["GH_TOKEN"] == EXPECTED_TOKEN else "other"


def main() -> int:
    with open(os.environ["TOLLGATE_ENVGH_SPEC"], encoding="utf-8") as f:
        spec = json.load(f)
    argv = sys.argv[1:]
    entry = {"argv": argv, "cwd": os.getcwd(), "env": sorted(os.environ),
             "gh_token": _token_outcome()}
    if "--input" in argv and argv.index("--input") + 1 < len(argv):
        path = argv[argv.index("--input") + 1]
        with open(path, encoding="utf-8") as f:
            entry["input"] = f.read()
        entry["input_mode"] = stat.S_IMODE(os.stat(path).st_mode)
    with open(spec["log"], "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    if spec.get("sleep"):
        time.sleep(spec["sleep"])
    sys.stdout.write(spec.get("stdout", ""))
    sys.stderr.write(spec.get("stderr", ""))
    return int(spec.get("rc", 0))


if __name__ == "__main__":
    sys.exit(main())
