# Task 9: revisione (commit 31b032f, base 843b378)

Revisore: Fable. Letti: cautele, regole del revisore, brief con D8 e D9, report, log RED e GREEN, esito della suite, il pacchetto del diff (una volta), decisione 10, vincoli globali, interfacce, review focus, copertura.

## Aderenza

- ✅ `github.parent(state, cwd, slug, n)` (`bin/tollgate_gate/github.py:164-175`): `GET repos/{slug}/issues/{n}/parent` con `--include`, 404 → `None`, ogni altro stato → `GhError`, come `github.issue`. In più rifiuta una risposta 200 senza `number` intero (booleani esclusi).
- ✅ `GateInputs.closes_issue` e `closes_parent`, con valore predefinito `None` (`model.py:82-83`).
- ✅ D9: la forma di `slice` si decide in un punto solo, `evaluate.declared_slice` (`evaluate.py:46-56`): oggetto con `issue` e `parent` interi, non booleani. La usano `verdict` (tramite `slice_child`), `issue` e `waiver_issue` (tramite `slice_ok`).
- ✅ Decisione 10, le tre condizioni: blocco con `slice` = (S, N) (`slice_child`, `evaluate.py:59-68`); S esiste, è aperta e non è una PR (`_issue_state` su S, `evaluate.py:752`); la madre letta è N (`evaluate.py:753-755`). La madre N deve restare aperta (`_issue_state` su N gira sempre, `evaluate.py:762`).
- ✅ Voci `slice_mismatch` e `slice_not_child` nella famiglia `issue`, con i testi della decisione 10 alla lettera; `closes_mismatch` resta per una PR senza `slice` valido.
- ✅ `waiver_issue` accetta «Closes #S» solo con `slice_ok` vero (`evaluate.py:127-130`); etichette, livello minimo e deroghe restano dell'issue N.
- ✅ `verdict` legge S e `…/parent` solo quando `slice_child` non è nullo, dentro il `try` delle altre letture (`verdict.py:146-153`): un `GhError` diventa «lettura da GitHub non riuscita», senza voci.
- ✅ `VERSION = "0.3.0"` e `plugin.json` `0.3.0`.
- ✅ D8: cambia solo `tests/test_p5_scripts.py:844`, con `VERSION` importata; `test_version_is_0_3_0` sta in `tests/test_manifest.py`; `tests/test_b1_scripts.py` e `tests/test_gate_evaluate.py:934`, `:969` non sono nel diff.
- ✅ I nove test del passo 1 ci sono; `test_tg_branch_with_other_closed_issue_is_red_and_no_waivers` è invariato. I test scrivono il blocco a mano.
- ✅ Sicurezza: blocco che mente, issue non figlia (madre diversa o 404), S chiusa, S che è una PR, S assente, PR da fork (`slice_child` dà `None` con `cross_repo`, e la famiglia `issue` esce prima, `evaluate.py:735`). In nessuno di questi casi valgono le deroghe.
- ✅ Log: RED 174 test, 6 fallimenti e 22 errori, tutti dei test nuovi; GREEN 370 test OK; suite 5283 test OK su 3.11 e 3.13, nessun avviso né «unclosed».
- ✅ Commit: oggetto `tollgate C5:`, riga `Co-Authored-By` di opus, nessun `__pycache__`, solo file della mappa del task. Nessun import nuovo, strati rispettati.
- ⚠️ Non verificabile senza rete: il comportamento vero di `GET …/parent` con il `GITHUB_TOKEN` (404 per un'issue senza madre, forma della risposta). La finta lo suppone e lo dichiara (`tests/fakegh.py:1220-1221`). La prova è di C6, come dice la decisione 10.

### I tre dubbi dell'implementatore

1. **Due funzioni invece di una (D9).** Accettato. D9 chiede un solo punto che decide la forma, e quel punto è `declared_slice`. `slice_child` aggiunge il confronto con ramo e «Closes», che serve a distinguere `slice_mismatch` da `closes_mismatch`. Non c'è logica duplicata.
2. **`verdict` legge solo quando il blocco dichiara proprio (S, N).** Accettato, ed è più stretto del brief nella direzione sicura: un corpo non fidato non può far leggere al gate un'issue a scelta. Un blocco che mente dà rosso `slice_mismatch` senza letture.
3. **La prova «nessuna lettura» sta in `test_gate_github`.** Accettato: `evaluate` è puro e non legge GitHub. Il test era verde anche in RED, quindi ne ho provato la sensibilità con una mutazione su una copia `git archive 31b032f` in `/tmp/tollgate-rev-…` (cancellata): con `verdict` che legge S e la madre senza guardare il blocco, 7 sotto-casi su 9 falliscono (senza blocco, i due blocchi che mentono, le quattro forme di D9). Il test regge.

## Punti di forza

- `slice_ok` controlla anche `facts.number == s`: le deroghe non valgono se i fatti letti non sono quelli di S.
- Le letture guidate dal corpo della PR sono ridotte al minimo, e la guardia lo prova sul log di `fakegh`, anche per la lettura di #12.
- `github.parent` rifiuta una risposta 200 malformata invece di trattarla come «nessuna madre».
- I test coprono i due lati di ogni condizione, compresi madre chiusa, S assente e livello minimo dalle etichette di N e non di S.
- Il test di programma passa da `bin/tollgate gate evaluate --publish` e prova insieme verdetto e deroghe.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

1. **La madre si confronta solo per numero** (`bin/tollgate_gate/github.py:171-175`, `evaluate.py:753`; imposto dal piano, decisione 10). Su GitHub una sotto-issue può avere la madre in un altro repo dello stesso proprietario. Se #S di questo repo ha per madre la #N di un altro repo, il gate la prende per figlia della #N del ramo. L'effetto è limitato: tutti gli altri controlli (blocco, spec, deroghe, livello) restano sull'issue N di questo repo, e cambia solo quale issue chiude il merge. Chi può collegare le issue può già rendere #S figlia vera di #N. Correzione possibile: in `github.parent` confrontare anche `repository_url` (o `url`) della risposta con lo slug, e dare `None` se è di un altro repo. La finta dà sempre la madre dallo stesso repo, quindi oggi nessun test lo vede. Da decidere con C6, che prova la rotta dal vivo.
2. **Più righe «Closes» nel corpo** (`bin/tollgate_analysis/prref.py:25-33`, non toccato dal task). Il gate guarda solo la prima riga con la parola chiave. Un corpo con «Closes #12» e poi «Closes #7» è verde come PR della fetta 1 e al merge GitHub chiude anche la madre. Il limite c'era già prima di C5 (una seconda riga chiudeva già un'issue a scelta) e `prbody` di tollgate non scrive due righe. Lo segnalo perché con le fette la conseguenza è la madre chiusa prima del tempo. Fuori dal task: da portare alla revisione finale o a `limiti.md`.
3. **La regola è scritta due volte** (`evaluate.py:96-106` e `:750-755`): `slice_ok` per le deroghe e la famiglia `issue` per le voci. Oggi coincidono, e dove differiscono (`facts.number == s`) la differenza va dal lato sicuro. Una modifica futura a una sola delle due le farebbe divergere. Rifinitura: far dipendere `slice_ok` dalle stesse due verifiche con un piccolo aiuto comune, o un test che leghi «nessuna voce rossa della fetta» a `slice_ok`.
4. **Manca il caso della fetta k > 1 nella guardia** (`tests/test_gate_github.py:928-946`). Il caso «PR normale con slice» usa `issue` = `parent` = 7. La forma vera di una fetta successiva è ramo `tg/Sk`, «Closes #Sk», `slice` = {issue: Sk, parent: N diverso}. Il percorso nel codice è lo stesso (S = N del ramo, quindi regola del nucleo), ma un sotto-caso con la madre diversa lo fisserebbe.
5. **Commento del test** (`tests/test_manifest.py:93`): corretto il rimando alla decisione 13. Nessuna azione. `test_version_is_0_3_0` andrà aggiornato a mano alla prossima versione: è voluto da D8.

## Valutazione

**Qualità del task:** Approvato.

**Motivo:** la regola della decisione 10 è implementata per intero e dal lato sicuro: un blocco che mente, un'issue non figlia, chiusa, assente o che è una PR danno rosso, e in nessuno di quei casi si applicano deroghe né si fanno letture guidate dal corpo. I rilievi sono solo minori; il primo e il secondo riguardano limiti del piano o del nucleo, da valutare in C6 o nella revisione finale.
