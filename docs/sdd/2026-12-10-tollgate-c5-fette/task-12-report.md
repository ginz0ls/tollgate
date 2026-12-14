# Task 12 di C5: report

Pagine d'uso, testi per il modello, revisione 41 della spec del nucleo, note datate nel progetto di C e nel piano principale, correzioni D4 e D14 nel piano di C5.

## Cosa ho fatto, file per file

- `tests/test_docs.py`: tre test nuovi (TDD) e l'import di `VERSION`.
  - `test_slices_page_mentions_dependency_form`: `bacheche.md` e `comandi.md` contengono `(dopo `, «dipendono solo dalla fetta 1» e «numerate da 1 a n»; `bacheche.md` non dice più «`Da fare`: tollgate non la usa».
  - `test_spec_adversary_knows_dependency_form`: `agents/spec-adversary.md` contiene `(dopo `, la regola mista («dipendono solo dalla fetta 1», «dalla precedente»), «numerate da 1 a n» e `approve spec`.
  - `test_version_in_docs_matches` (D8): la frase «La versione corrente del plugin è la `X`» di `emergenze-e-aggiornamenti.md` compare una volta e vale `tollgate_core.VERSION`, che è `0.3.0`; la pagina nomina `tollgate-config/0.3.0`. Le righe «Dalla 0.2.0» di `limiti.md` non si guardano.
- `docs/uso/bacheche.md`:
  - introduzione e colonna `Da fare` (riga 90): ora ospita le schede delle fette;
  - conferme `sì` → `sì` o `si` (token remove, telegram chat, telegram remove, elenco dei comandi);
  - «Quando si aggiornano»: il passo delle fette gira prima dell'uscita «nessun evento nuovo»;
  - `board sync` non ricalcola le schede, ma fa avanzare le fette del repo; paragrafo nuovo su `board sync` (tre svuotamenti, una riga, `bacheche: fette non avanzate: …`, fuori da un repo);
  - `board align`: rimette anche la scheda della fetta 1;
  - sezione nuova «Le fette di un lavoro grande», con sette sottosezioni: la forma `(dopo …)`, la regola mista, la numerazione 1..n e i rifiuti di `approve spec`; cosa crea tollgate (titolo, ripiego, corpo, collegamenti, dipendenze, `board sync`); la PR della fetta 1 (`Closes #S1`, `slice`, voci rosse del gate `slice_mismatch`, `closes_mismatch`, `slice_not_child`, `issue_invalid`, gate 0.3.0, `pending` e ripiego); le altre fette con `start --spec` (rifiuti e avvisi); la madre chiusa da tollgate; la spec cambiata dopo l'approvazione (fette tolte, anche in coda); le schede in `Da fare` e la fetta 1 che segue la madre, con il costo; doppioni (S22), due sotto-issue sulla stessa fetta, sotto-issue scritta a mano, issue chiusa a mano; più computer con `adopt`;
  - il filtro: il titolo della sotto-issue passa dal filtro, con il ripiego.
- `docs/uso/comandi.md`: `start --spec` (riconoscimento, rifiuti, avvisi, coda spenta); `approve spec` (numerazione 1..n, `(dopo …)`, regola mista, rifiuti, sotto-issue con le bacheche accese, proposta a testo con le bacheche spente, riapprovazione); `finish open-pr` (fetta 1); `adopt` (fette da GitHub); conferme `sì` o `si` (righe 140, 147, 149); `board` con `board sync` e le fette.
- `docs/uso/gestionale.md`: i quattro `kind` nuovi dell'evento `sync`; `slice_of` e `depends_on` nella fotografia (decisione 15), con la madre solo quando tollgate ha messo in coda le sotto-issue; la riga 71 aggiornata; nei limiti noti le chiavi stringa di `slice_of.plan` e la madre che sparisce dalla fotografia dopo il merge della fetta 1.
- `docs/uso/emergenze-e-aggiornamenti.md`: la frase sulla versione corrente `0.3.0`, `init --update` e `tollgate-config/0.3.0`, il gate vecchio che dà `closes_mismatch`.
- `docs/uso/limiti.md`: sezione nuova «Le fette» con quattro voci `###`:
  - «La madre di un lavoro a fette può restare aperta»: nessun comando vede il merge; sotto-issue chiusa dopo l'ultimo merge; fetta k > 1 mai creata (`failed`); fetta partita senza token o non riconosciuta (madre nulla); ripiego `Closes #N` con S1 aperta; issue chiusa a mano che conta come unita; madre chiusa a mano con la PR della fetta 1 rossa per `issue_invalid`.
  - «Le dipendenze tra le fette le controlla solo `start`»: fette senza `--spec` o con le bacheche spente; issue fatte a mano o di chi non è il proprietario; dipendenze tolte che restano; titoli vecchi dopo una rinumerazione; riconoscimento senza marcatore (extra 3); doppione col numero più basso (extra 2); riapprovazione da una fetta.
  - «La PR della prima fetta si fida di ciò che GitHub dice della madre»: madre confrontata solo per numero (extra 4, C6); solo la prima riga `Closes` (extra 5); `GET …/parent` con il `GITHUB_TOKEN` non provato, con l'esito `error`.
  - «La coda delle fette lavora a ogni hook»: il lucchetto a ogni hook finché il piano non è `complete`, per sempre con una creazione abbandonata (revisione del Task 5); `slice_of:` illeggibile di un lavoro chiuso che fa fallire `advance` a ogni hook con una riga in `board-errors.log` (extra 1); la scheda della madre in ritardo con le sotto-issue in coda (D11).
- `skills/approve/SKILL.md`: la voce `spec` dice il rifiuto della forma, che con le bacheche accese le sotto-issue le crea tollgate (l'agente non le crea né le propone), il recinto con il comando di avvio e le righe `fetta k tolta`; con le bacheche spente resta la proposta a testo.
- `skills/start/SKILL.md`: i rifiuti delle fette (dipendenza non unita, fetta 1, non elencata, GitHub giù, da non aggirare), gli avvisi delle fette e l'avviso sulla versione del gate.
- `agents/spec-adversary.md`: solo la voce `## Fette previste` del pitch: numerazione 1..n obbligatoria, `(dopo a, b)`, regola mista, rifiuto di `approve spec` come rilievo `major`, dipendenza presupposta e non dichiarata come rilievo.
- Spec del nucleo, revisione 41:
  - riga della revisione: la 41 in testa, la 40 diventa «Revisione 40: …»;
  - 1.2: blocco «Limiti nuovi in C5 (rev 41):» con le quattro voci in grassetto uguali ai titoli di `limiti.md` (`test_limits_match_spec_1_2`);
  - 3.1: `snapshot` (`slice_of` e `depends_on`), `board token …` (D1, `CONFIRM`), `board sync` (le fette, tre svuotamenti, errore di `advance` che non cambia l'uscita);
  - 5: paragrafo «Rev 41» (forma, regola mista, rifiuti, sotto-issue, riapprovazione, `not_mother`);
  - 6.1: paragrafo «Le fette in `start --spec`»;
  - 6.2, punto 5: l'esito con la coda accesa;
  - 6.4: paragrafo «La PR della fetta 1» (`pr_target`, `pending`, `ready`, `fallback`, avviso della versione, `advance` prima del bersaglio);
  - 9.2: riga «Issue della PR» con `slice_child`, `slice_not_child`, `slice_mismatch`, `closes_mismatch`, `issue_invalid`, `error`;
  - 12.2: riga `meta` con `slice_plan:` e `slice_of:`; voce nuova «Le fette» (tipi, `advance`, `close_parent`, S22, schede); la frase su `field_value` corretta per D4;
  - 18.1: `"slice": null` nel JSON e il paragrafo sul campo (30 campi);
  - 20: riga 41.
- Progetto di C: note del 12/12/2026 in 4.2 (decisione 19), 5 (decisioni 1-3, 7, 8, 10, 11, con la forma delle dipendenze), 8 (decisioni 11 e 18, allineamento e fette fatte a mano), 12 (decisione 2, i nomi nuovi).
- Piano principale: riga delle revisioni (41 dopo C5), stato al 12/12/2026 con C5 costruita, riga C5 della sezione 2, sezione 3 (fotografia con `slice_of`, riga nuova C5 → C6), sezione 8 con le voci chiuse (righe 160, 198, 203, 230 M1, 235 M1, 239) e la 199 rinviata a C6.
- Piano di C5: D14 (`prblock.py:11-36`, `init.py:573` e `:781`, il canarino guarda chi importa `ghqueue`) e la correzione datata della decisione 20 per D4.

## Test: RED e GREEN

- RED (`task-12-red.log`): i tre test falliscono, 13 sotto-test, `exit 1`. La forma `(dopo ` e le frasi mancavano dalle pagine e dall'avversario; la frase sulla versione corrente non c'era (`[] != ['0.3.0']`).
- GREEN (`task-12-green.log`): `tests.test_docs` su Python 3.11.16 e 3.13.5, 16 test, OK su tutte e due.

## Suite

Lanciata con `PYTHONWARNINGS=error::ResourceWarning tests/run`, log in `suite-task-12.log`, dopo i test mirati e con i file già aggiunti a git. Copre anche il commit 14bed38 del Task 10.

- Python 3.11.16: `Ran 5324 tests in 6693.024s`, `OK (skipped=16)`.
- Python 3.13.5: `Ran 5324 tests in 4288.505s`, `OK (skipped=14)`.
- `exit 0`.

Nessun fallimento in adopt, start, slicegh o gh. La corsa è lenta perché la macchina era carica (load average fino a 20). Dopo la suite ho rilanciato `tests.test_docs` su tutte e due le versioni di Python, per il ritocco di `gestionale.md` (vedi gli scostamenti): 16 test OK su ciascuna, in coda a `task-12-green.log`.

Commit: `4469acd`.

## File cambiati

- `agents/spec-adversary.md`
- `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`
- `docs/superpowers/plans/2026-12-10-tollgate-c5-piano-a-fette.md`
- `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`
- `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`
- `docs/uso/bacheche.md`
- `docs/uso/comandi.md`
- `docs/uso/emergenze-e-aggiornamenti.md`
- `docs/uso/gestionale.md`
- `docs/uso/limiti.md`
- `skills/approve/SKILL.md`
- `skills/start/SKILL.md`
- `tests/test_docs.py`

`evals/_kit/` non cambia (verificato nel brief: la fixture `calc-l2-tre-fette.md` è numerata 1., 2., 3. e i grader di e3 non leggono i testi nuovi).

## Scostamenti

- **Sezione 10 della spec del nucleo:** non ha niente di C5 (è la sezione che il brief elencava). `open-pr` e il bersaglio della PR stanno in 6.4, la regola del gate in 9.2; la riga 41 della tabella 20 dice che la 10 non cambia.
- **6.2 e 6.4 della spec**, non elencate nel brief: le ho toccate perché descrivono `approve spec` e `open-pr`, che C5 cambia.
- **Il test D8** cerca la frase esatta «La versione corrente del plugin è la `X`» e controlla anche `VERSION == "0.3.0"` e `tollgate-config/0.3.0` nella pagina: al prossimo cambio di versione il test va aggiornato con la pagina, apposta.
- **`gestionale.md` ritoccata durante la suite:** una precisazione («quando tollgate ne ha messo in coda le sotto-issue», perché `slice_info` dà `None` alla madre senza piano) è entrata dopo il lancio della suite. Il testo non tocca nessun ago dei test; ho rilanciato `tests.test_docs` dopo la suite (vedi sopra).
- **La decisione 20 del piano di C5** non l'ho riscritta: ho aggiunto una correzione datata (D4), per lasciare la storia leggibile.

## Autorevisione

- Ogni frase nuova sulle fette l'ho controllata sul codice: `slicing.py` (`advance`, `_complete`, `slice_info`, `plan_slices`), `l2acts.py` (`_slice_lines`, `_start_fence`, `_removed_lines`, i `Refused`), `start.py` (`_slice_of`, `OFF_NOTE`, l'avviso della versione), `slicegh.py`, `board_cli.py` (`sync`, `_advance`, `SYNC_DRAINS = 3`, `CONFIRM`), `ghops.close_parent` e `set_field`, `evaluate.slice_child`, `declared_slice`, la regola dell'issue della PR, `verdict.inputs_from_github` (una `GhError` diventa `error`), `github.parent`, `boards.py` (la scheda di S1 in `align` e in `refresh`), `snapshot.py`, `outbound.KINDS`, `prstate.detect`.
- Due frasi le ho corrette dopo la verifica: in `bacheche.md` `slice_mismatch` vale solo con un `slice` dichiarato e diverso (senza `slice` è `closes_mismatch`); nella spec un errore di `advance` in `board sync` non cambia l'uscita (prima avevo scritto «uscita 1»). In `limiti.md` il caso «per sempre» è una creazione di sotto-issue abbandonata (`failed`), non un collegamento.
- Nessun percorso locale, nome utente o host nei documenti (`/usr/bin/grep -ra`); nessun em dash nelle righe aggiunte.
- File approvati non toccati; `agents/` solo `spec-adversary.md`, solo la voce delle fette.

## Dubbi

- `limiti.md` dice che con il `GITHUB_TOKEN` senza accesso a `GET …/parent` il verdetto è `error` «e serve una correzione del gate»: è la lettura del codice (`GhError` → `Evaluation(errors=…)`), non una prova su GitHub vero, che resta a C6.
- Nella 1.2 della spec le voci delle fette sono quattro, raggruppate, invece di una per limite: la regola del test vuole i titoli uguali a quelli di `limiti.md`, e una voce per ogni caso avrebbe fatto una pagina di quindici titoli quasi uguali. Se il controller preferisce una voce per caso, è un cambio meccanico.

## Giro 1

Rilievi di `task-12-review.md`: 1 Important e 8 Minor, tutti corretti e verificati sul codice del ramo. Commit `ec12c52`, senza amend.

- **I1** (TDD): test nuovo `test_spec_slice_field_for_every_ready_target`, rosso prima (`task-12-giro1-red.log`, `exit 1`) e verde dopo. Spec 18.1: `slice` vale per ogni bersaglio `ready`, cioè nella PR della fetta 1 (S1) e in quella di una fetta k > 1 con la madre nota (Sk), dove il gate segue la regola di sempre (`openpr.py:527-528`, `slicing.py:466-471`, `evaluate.slice_child` dà `None` con S = N). Spec 6.4: `ready` scrive `Closes` della sotto-issue (S1 o Sk). `bacheche.md`, «Le altre fette»: il blocco dichiara `slice` quando `start` ha riconosciuto la fetta. Le skill e le altre pagine non dicevano la cosa sbagliata.
- **M1**: in `limiti.md` e nella 1.2 della spec, un 404 di `…/parent` dà rosso `slice_not_child` (`github.py:169-170`, `evaluate.py:753-755`); un altro errore dà `error`.
- **M2**: in `gestionale.md` la madre ha `slice_of` anche col piano ricostruito da `adopt`; `null` anche per un lavoro grande approvato con le bacheche spente e per una fetta avviata senza `--spec`.
- **M3**: in `bacheche.md` «Cosa esce dalla macchina» nomina il titolo della fetta, e la riga 164 dice «Sulle bacheche l'unico testo…».
- **M4**: `limiti.md` (e la 1.2) mette tra i casi della madre aperta la fetta avviata senza `--spec` (`start.py:584-585`).
- **M5**: `limiti.md` (e la 1.2) dice il costo della decisione 16: con più fette di prima, la madre si chiude al vecchio n.
- **M6**: `bacheche.md`, la sotto-issue scritta a mano conta per le dipendenze solo se l'ha scritta il proprietario del repo (`slicegh.children`, `_ours`).
- **M7**: piano principale, voce S22: «Chiusa da C5 senza codice» (decisione 12).
- **M8**: spec 6.2, punto 5: un solo rimando «(5)».

Test (python3.11 e python3, senza la suite completa, come chiesto):

```
$ python3.11 -B -m unittest tests.test_docs tests.test_manifest ; python3 -B -m unittest tests.test_docs tests.test_manifest
== Python 3.11.16
Ran 87 tests in 1.865s
OK
== Python 3.13.5
Ran 87 tests in 1.542s
OK
```

Log in `task-12-giro1-red.log` e `task-12-giro1-green.log`. Non ho toccato skill né agenti. Ho lanciato `test_manifest` lo stesso, perché costa poco.
