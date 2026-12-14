# Task 12 di C5: ri-revisione del giro 1

Commit della correzione: `ec12c52` (ramo `c5-fette`), sopra `4469acd`. Sola lettura. Letto `git show ec12c52` e, per ogni frase nuova, il codice dello stesso commit. Un controllo eseguito: `tests.test_docs` su una copia `git archive ec12c52` resa repo in `/tmp/tollgate-rev-XXXXXX` (cancellata), 17 test verdi con `python3.11` e con `python3`. La suite non è stata rilanciata.

## Verdetti sui rilievi

**I1. Spec 18.1 e 6.4: `slice` non è «solo nella PR della fetta 1».** INDIRIZZATO.
- `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:2344`: `slice` vale `{"issue", "parent", "k", "n"}` con il bersaglio `ready`, nella PR della fetta 1 (S1, N, 1) e in quella di una fetta k > 1 con la madre nota (Sk, N, k), altrimenti `null`. Regge su `openpr.py:527-528` e `slicing.py:466-471` (madre nulla → `None`, quindi `null`) e sulla decisione 7.
- La frase aggiunta «il gate segue la regola di sempre e non legge la madre» regge: per k > 1 il ramo e «Closes» danno lo stesso numero, `evaluate.slice_child` rende `None` (`evaluate.py:66-67`) e `verdict.py:150-151` non chiama `github.parent`.
- `…nucleo-design.md:776` (6.4): «`ready` scrive `Closes` della sotto-issue (S1 per la fetta 1, Sk per le altre, che è anche l'issue del loro ramo)». Regge.
- `docs/uso/bacheche.md:220`: il blocco dichiara `slice` quando `start` ha riconosciuto la fetta, e il gate lì non lo controlla. Regge (`slicing.py:469-471`, `evaluate.py:750-761`).
- Altre pagine: cercate tutte le frasi sul campo `slice` in `docs/uso`, `skills`, `agents`, nelle due spec e nel piano principale. Nessun'altra dice `null` fuori dalla fetta 1 (il progetto di C, righe 146-147, e la 9.2 parlano solo della fetta 1, senza escludere le altre).
- Test: `tests/test_docs.py:463-472`, `test_spec_slice_field_for_every_ready_target`. Rosso prima (`task-12-giro1-red.log`, `exit 1`), verde sulla copia. Per la 18.1 c'è un'asserzione positiva; per la 6.4 solo l'assenza della frase vecchia (la sezione esiste, riga 747, quindi non è a vuoto).

**M1. Il 404 di `…/parent` dà `slice_not_child`, non `error`.** INDIRIZZATO. `docs/uso/limiti.md:156` e spec `:127`. Regge su `github.py:169-170` e `evaluate.py:753-755`; anche con l'issue assente il rosso `slice_not_child` c'è (`github.issue` rende `None` con un 404, `github.py:153-154`).

**M2. `slice_of` della madre con il piano di `adopt`; `null` con le bacheche spente.** INDIRIZZATO. `docs/uso/gestionale.md:52` e `:54`. Regge su `slicing.record_plan_from_github` (`slicing.py:553-573`), `plan_slices` che con la coda spenta esce senza scrivere (`slicing.py:277-278`), `start.py:504-512` e `:587-588` (senza `--spec` nessuna `slice_of:`), `slice_info` (`slicing.py:586-593`).

**M3. «Cosa esce dalla macchina» non nominava il titolo della fetta; riga 164.** INDIRIZZATO. `docs/uso/bacheche.md:596` e `:164` («Sulle bacheche l'unico testo…»). Regge su `slicing._issue_payload` (`slicing.py:252-256`: corpo fisso con soli numeri) e sull'elenco delle scritte in coda (nessun altro testo da un file).

**M4. Tra i casi della madre aperta mancava la fetta avviata senza `--spec`.** INDIRIZZATO. `docs/uso/limiti.md:134` e spec `:125`. Regge su `start.py:587-588` e `slicing._closed_slices`. Vedi il danno nuovo N1 sulla forma della riga di `limiti.md`.

**M5. Il costo della decisione 16.** INDIRIZZATO. `docs/uso/limiti.md:148` e spec `:126`. Regge sulla decisione 16 e su `ghops.close_parent` (`ghops.py:944-951`: contano solo le sotto-issue con marcatore e autore, almeno n).

**M6. Sotto-issue a mano: solo se dell'autore proprietario.** INDIRIZZATO. `docs/uso/bacheche.md:262`. Regge su `slicegh.py:52-54` e `:63`.

**M7. S22 senza la nota «chiusa da C5».** INDIRIZZATO. `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md:179`. Regge sulla decisione 12, e `bacheche.md:260` lo dice davvero.

**M8. Rimando «(5)» doppio in 6.2.** INDIRIZZATO. Spec `:460`: ne resta uno, in fondo alla frase.

## Danni nuovi nel diff della correzione

- **N1 (Minor).** `docs/uso/limiti.md:134`: «una fetta avviata senza `--spec`: … al suo merge nessuno controlla la madre» sta nell'elenco «La madre resta aperta», ma la madre resta aperta solo se quella fetta è l'ultima a essere unita: il merge di una fetta registrata dopo di lei la chiude lo stesso (la sotto-issue ha il marcatore e conta, `ghops.py:944-951`). La riga accanto (`:135`) lo dice con «se è l'ultima a essere unita», e la spec `:125` è precisa («la cui ultima fetta è avviata senza `--spec`»). Basta aggiungere la stessa condizione.
- **N2 (Minor).** Spec `:2344`: la frase inserita ha staccato il pronome dal suo nome. Ora si legge «…il gate segue la regola di sempre e non legge la madre; il gate lo legge con `evaluate.declared_slice`», dove «lo» è il campo `slice` di due frasi prima e sembra contraddire «non legge». Basta «il gate legge `slice` con…» in una frase sua.

Nessun danno Critical o Important. Nessun em dash nelle righe aggiunte; oggetto del commit e `Co-Authored-By` a posto; toccati solo documenti e `tests/test_docs.py`.

## Osservazioni fuori ambito

- Il commit `ec12c52` è stato fatto con i soli `tests.test_docs` e `tests.test_manifest` («senza la suite completa, come chiesto» nel report). Le cautele di C5 vogliono `tests/run` verde prima di ogni commit: se la scelta è del controller, la suite va comunque lanciata prima di chiudere il task.
- Spec `:2344`, più avanti nello stesso capoverso: «`prblock.FIELDS` ha 29 campi» (nota storica di P4) accanto a «l'ultimo dei 30 campi». Non toccato dal giro.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important. Due Minor nuovi (N1, N2), di una riga l'uno.
