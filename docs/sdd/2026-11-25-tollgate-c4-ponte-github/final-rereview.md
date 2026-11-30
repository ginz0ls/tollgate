# Ri-revisione del giro di correzione dopo la revisione finale (C4a)

Ri-revisore: Fable, sola lettura. Data: 29/11/2026. Base `58612c8`, correzioni non ancora committate.

Come ho lavorato:

- Letto `final-fix-wip.diff` una volta. L'impronta del `git diff` del worktree coincide con `final-fix-wip.sha` (`8e0164282be3ea69`), prima e dopo il mio lavoro: il worktree non è stato toccato.
- **Il report dell'implementatore (`final-fix-report.md`) non c'era ancora**: ho lavorato dal diff e dai file. Non ho quindi potuto controllare gli output RED dichiarati.
- Prove su una copia `git archive HEAD` più i 12 file modificati, in `/tmp/tollgate-finale-…`, resa repo, con `HOME`, `TOLLGATE_STATE` e `TMPDIR` temporanei, `TOLLGATE_GH` = il `fakegh` della copia, `python3 -B`, `PYTHONWARNINGS=error::ResourceWarning`. Nessun test nel worktree, nessun `gh` vero, nessuna rete.
  - `tests.test_ghdrain tests.test_ghcli tests.test_ghops tests.test_board_cli`: 155 test, OK.
  - `tests.test_docs tests.test_c4_probe tests.test_p4_ghguard tests.test_outbound_canaries tests.test_layers tests.test_ghqueue`: 187 test, OK.
  - `python3 -B spikes/c4/probe.py controlla`: uscita 0, ultima riga `controlla: riuscita`.
  - Una sonda mia (4 casi su `DrainCase`), descritta sotto F1 e F2.
- Alla fine: nessun processo rimasto dalla copia, nessun `__pycache__`, `HOME` temporanea vuota, cartella cancellata. La suite completa non l'ho lanciata.

### Verdetti sui rilievi

**F1 (important) — doppione dopo un 500 a corpo vuoto sotto `board sync` seguito dallo svuotamento normale.** INDIRIZZATO.
`bin/tollgate_core/ghdrain.py:225`: la condizione è `if _held_by_first_wait(conn, item, at()):`, senza `force and`. Docstring aggiornata (`:100-106`). Test nuovo `tests/test_ghdrain.py` `test_first_wait_after_uncounted_failure_holds_every_drain`.
Sequenza del revisore rifatta sulla copia (`api_500_after` sulla creazione dell'issue, `list_lag`):

```
dopo sync (force):        retry 1, pending, attempts 0, transient, next_at nel passato, issue col marcatore [101]
kick a +2, +10, +31, +45, +59 s:  True, False, False, True, False
5 drain normali nei 60 s: 0 chiamate, [101], pending, attempts 0, 0 eventi sync nuovi
board sync a +20 s:       0 chiamate, [101]
drain a +60 s (lista aggiornata): done, attempts 0, [101]
```

Nessuna chiamata e una sola issue a 5 s; a 60 s la voce riparte e adotta, senza doppione. `kick` non entra in un ciclo: nei 60 s avvia al più due svuotatori (uno ogni `KICK_INTERVAL_S`), che non chiamano `gh`, non scrivono eventi e non contano tentativi. I test esistenti sulle attese (`test_force_respects_first_wait_for_check_first` e gli altri di `test_ghdrain`, `test_ghqueue`) restano verdi. Le frasi dei documenti corrispondono al codice: `docs/uso/bacheche.md:271`, piano principale `:174`, progetto di C `:166`, spec `:1670`, `:2218`, `:2413`.

**F2 (minor) — le chiamate del client `agent` fatte da `ghops` non fissavano github.com.** INDIRIZZATO.
`bin/tollgate_core/ghcli.py:373-386` (`pin_host` in `call`), `:408`, `:429`, `:433-443` (`_call_with_input`, `graphql`, `rest`); `bin/tollgate_core/ghops.py:172` e `:190` (`pin_host=True`). Test `test_pin_host_without_token` (`tests/test_ghcli.py`) e `test_agent_calls_pin_github_com` (`tests/test_ghdrain.py`).
Sulla copia, con `GH_HOST` e `GH_DEBUG` impostati, una voce `assignee`: due chiamate `agent`, `argv` = `api --hostname github.com …`; nell'ambiente del figlio `GH_HOST` e `GH_DEBUG` restano e non c'è `GH_TOKEN` (ambiente senza token invariato). `ghcli.run` (`:135`) non è nel diff. `bin/tollgate_gate/` non è nel diff. `probe.py controlla` esce 0 e `test_c4_probe` e `test_p4_ghguard` sono verdi: la guardia `c4` ammette ancora ogni chiamata della sonda (la sonda chiama `ghcli.rest`/`graphql` senza `pin_host`, quindi le sue forme non cambiano). Frase nella spec `:1355`, vera sul codice.

**F3 (minor) — `comandi.md` senza la riserva sul login di `gh`.** INDIRIZZATO. `docs/uso/comandi.md:142`: «(solo con un token fatto apposta, non con il login di `gh`)».

**F7 (minor) — con tollgate spento gli hook non svuotano, e la pagina non lo diceva.** INDIRIZZATO. `docs/uso/bacheche.md:76`, ultima frase. Vera: `board_cli.sync` non guarda `OFF`.

**Triage 13 — `CONFIRM` accetta `si`; pseudo-terminale; flussi dei rifiuti.** INDIRIZZATO. `bin/tollgate_core/board_cli.py:27` (`CONFIRM = ("sì",)`), `:141` e `:153` (rifiuti di `token remove` sullo stderr; la firma non cambia, `err` c'era già); `docs/uso/bacheche.md:48` (terminale finto: sostituire o cancellare, mai leggere); test in `tests/test_board_cli.py` (`si` e `SI` rifiutati, stderr).

**Triage 33 — rapporto: la mancata notifica detta come fatto.** INDIRIZZATO. `docs/verifiche/2026-11-25-c4-sonda.md:78`: «Spiegazione del controller, non vista dalla sonda: …». Le righe 34 e 57 non sono toccate: giusto, la riga 34 del triage è «nessuna azione».

**Triage 67 — riga del registro senza l'ora; «avvio di sessione» due volte.** INDIRIZZATO. `docs/uso/bacheche.md:53` e `:152` (`<ora> ValueError: …`, come `ghdrain.log_error`, `ghdrain.py:72`).

**Triage 68 — `$HOME` tra le forme di `Read` e `Grep`.** INDIRIZZATO. `docs/uso/bacheche.md:231` (tolto) e `:234` (spostato alla riga di Bash).

**Triage 69 — piano principale, motivo di blocco sconosciuto.** INDIRIZZATO. Piano principale `:179`. Vero sul codice: `kick` prende ogni eccezione e torna falso (`ghdrain.py:352-353`), la riga d'avvio manca (`snapshot._queue` e `session._queue_line` prendono il `DbError`).

**Triage 70 — piano principale, «non tocca lo stato».** INDIRIZZATO. Piano principale `:181`: «non crea né migra il DB».

**Rinvio F4 nel piano principale.** INDIRIZZATO. Piano principale `:183`.

**Rinvio F5 nel piano principale.** INDIRIZZATO. Piano principale `:184`.

**Rinvio F6 nel piano principale.** INDIRIZZATO. Piano principale `:185`.

### Danni nuovi nel diff della correzione

Nessuno Critical o Important. Controlli fatti, con l'esito:

- **Chi chiama `ghcli.rest`/`graphql` senza il parametro nuovo**: niente `--hostname` senza token, `--include` nello stesso posto (provato sulla copia; `test_token_call_pins_hostname` verde). I chiamanti sono `ghops`, `board_cli.token_check` (con token) e `probe.py`: invariati gli ultimi due.
- **La prima attesa trattiene solo ciò che deve**: una voce `assignee` fallita senza contare sotto `force` parte al drain normale 5 s dopo; una voce `issue` mai fallita parte subito; voci `issue` con classe `auth`, `rate_limit`, `rejected` partono subito. Un fallimento contato ha già `next_at` a +60 s o più, quindi per lui non cambia niente; `board retry` e la sostituzione azzerano la classe (`ghqueue.py:110`, `:266`).
- **`CONFIRM` solo `sì`**: nessun test rotto, la pagina e `comandi.md` dicevano già «scrivi `sì`»; nessun documento nomina `si`.
- **Frasi nuove di pagine, spec, piano**: controllate una per una sul codice, corrispondono.
- **Rapporto della sonda** (conteggi con `/usr/bin/grep`, valori letti da `ghguard.py` senza stamparli): login 0, nome del repo di prova 0 (intero e senza proprietario), `/home/` 0, id di nodo 0, numeri di 6 o più cifre 0, forme di token 0; `Esito: riuscita con differenze` 1; righe `| S<n> |` 22.

Minor (non bloccano):

- **Minor** — `bin/tollgate_core/ghdrain.py:225`: una voce `check_first` fallita sotto `board sync` senza rete (il modello nella sandbox) ora aspetta 60 s anche per lo svuotamento normale, e con lei il resto del suo gruppo. È il prezzo voluto di F1 (non si distingue da un timeout dopo la scrittura); la pagina (`bacheche.md:156`, «Il modello e la rete») non lo dice.
- **Minor** — `tests/test_ghdrain.py` `test_first_wait_after_uncounted_failure_holds_every_drain`: riscrive il file dei dati di `fakegh` a mano per togliere il ritardo, invece di un aiuto di `DrainCase`. Qualità del test, nessuna garanzia toccata.

### Osservazioni fuori ambito

- `docs/uso/bacheche.md:134`: «`board sync` manda subito le voci in coda, senza aspettare le attese» non nomina l'eccezione della prima attesa di una creazione già fallita. C'era già prima di questo giro (l'attesa sotto `force` esiste dal Task 9).
- Piano di C4a `:250` riporta `token_remove(state, *, stdin, ask, out) -> int` senza `err`: il parametro facoltativo c'era già prima di questo giro.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.

Riserva: il report dell'implementatore non era ancora scritto e la corsa della suite completa era in corso; il verdetto vale per il diff con impronta `8e0164282be3ea69`.
