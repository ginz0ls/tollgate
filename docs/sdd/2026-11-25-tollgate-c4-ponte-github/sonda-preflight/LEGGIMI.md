# Sonde dello scan pre-flight di C4a (27/11/2026, HEAD b8ff62a)

Rilancio: `bash rilancia.sh [ref]` (copia `git archive` in `/tmp/tollgate-preflight-XXXXXX`, cancellata all'uscita; nessuna rete, nessuno stato vero).

| File | Cosa |
|---|---|
| `fake_tollgate.py` | finto `bin/tollgate`: risponde al hook, poi doppio `fork` della decisione 17 (primo figlio `setsid`, nipote con 0-2 su `/dev/null` e descrittori da 3 in su chiusi, `execv`); `PF_MODE=noclose` è il controllo senza chiusure |
| `grandchild.py` | il nipote: scrive PID, sessione, padre e descrittori; dorme 8 s; scrive la sentinella |
| `detached_probe.py` | lancia `hooks/run SessionStart` della copia su un repo attivo (`[hooks] timeout_s = 1`: cane da guardia a 3 s), `HOME` e `TOLLGATE_STATE` temporanei, stdout e stderr del wrapper su pipe; ferma il nipote per PID se è ancora vivo |
| `detached-esito.txt` | uscita della prova (due interpreti, due modi) |
| `spawn_probe_test.py`, `spawn-esito.txt` | lo stesso doppio `fork` dentro `unittest` con `PYTHONWARNINGS=error::ResourceWarning` |
| `fast_exit_snippet.sh` | prototipo dell'uscita rapida di `PreToolUse` per `Read` e `Grep` (non è il codice del Task 2) |
| `fast_exit_measure.py`, `fast-exit-esito.txt` | misura del wrapper di oggi e del prototipo |

Esiti in breve: vedi la sezione 0 di `../preflight-scan.md`.
