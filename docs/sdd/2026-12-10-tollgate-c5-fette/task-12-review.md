# Task 12 di C5: revisione

Commit rivisto: `4469acd` (ramo `c5-fette`). Sola lettura. Un solo controllo eseguito, su una copia `git archive 4469acd` in `/tmp/tollgate-rev-XXXXXX` (cancellata): l'esempio di `## Fette previste` di `bacheche.md` e cinque casi limite passati a `specdoc.slice_entries` e `slice_deps`. La suite non è stata rilanciata.

## Aderenza

### Brief e decisioni del controller

- ✅ `bacheche.md`: sotto-issue, dipendenze, schede in `Da fare` (riga 90), madre chiusa, S22, conferme `sì` o `si`, `board sync` e `board align` con le fette.
- ✅ `comandi.md`: `start --spec` (dipendenze, fetta 1, coda spenta), `approve spec` (numerazione 1..n, regola mista, sotto-issue), `finish open-pr`, `adopt`, `board sync`.
- ✅ `gestionale.md`: i quattro `kind` nuovi, `slice_of` e `depends_on`, la riga 71, la madre che esce dalla fotografia.
- ✅ `limiti.md`: tutti gli undici casi del brief ci sono, nelle quattro voci (vedi il dubbio 2).
- ✅ `emergenze-e-aggiornamenti.md`: `0.3.0`, `init --update`, `tollgate-config/0.3.0`.
- ✅ `skills/approve/SKILL.md`, `skills/start/SKILL.md`, `agents/spec-adversary.md` (solo la voce `## Fette previste`).
- ✅ Progetto di C: note del 12/12/2026 in 4.2, 5, 8, 12, con le decisioni 1, 7, 8, 10, 11, 19.
- ✅ Piano principale: stato, riga C5, sezione 3, voci della sezione 8 (160, 198, 203, 230 M1, 235 M1, 239 chiuse; 199 rinviata a C6).
- ✅ Nota del Task 5 (lucchetto a ogni hook, per sempre con una k in `failed`): `limiti.md:159`, spec 1.2. Regge su `slicing.py:380` (`tx` → `BEGIN IMMEDIATE`, `db.py:238`) e `_complete` (`slicing.py:345-348`).
- ✅ D1: spec 3.1 (`board token …`), riga della revisione e tabella 20. `board_cli.py:37`.
- ✅ D4: spec 12.2 e correzione datata nella decisione 20 del piano di C5. Regge su `ghops.py:560-561`.
- ✅ D8: `test_version_in_docs_matches` guarda solo la frase di `emergenze-e-aggiornamenti.md`.
- ✅ D11: `limiti.md:159`, spec 1.2.
- ✅ D14: `prblock.py:11-36`, `init.py:573` e `:781` (verificate sul codice), «importa `ghqueue`».
- ❌ Spec, revisione 41, sezione 18.1: la frase sul campo `slice` non regge sul codice (rilievo I1).

### Righe del lancio (1-6)

1. ✅ `slice_of:` illeggibile di un lavoro chiuso: `limiti.md:159`, spec 1.2. Regge: `_closed_slices` non filtra sul merge e `_decode_of` gira prima di `_merge_detected` (`slicing.py:415-445`), `boards._slices` scrive in `board-errors.log` (`boards.py:881-884`).
2. ✅ Numero più basso e `not_listed`: `limiti.md:147`, `bacheche.md:260`, spec 1.2 e 6.1. Regge su `slicegh.py:67` e `:85-86`.
3. ✅ `children` senza marcatore, chiusura con marcatore: `limiti.md:147`, spec 1.2. Regge su `slicegh.py:57-69` e `ghops.py:944`.
4. ✅ Madre confrontata solo per numero (C6): `limiti.md:153`, spec 1.2 e riga 41. Regge su `evaluate.py:113` e `:753`.
5. ✅ Solo la prima riga «Closes»: `limiti.md:154`, spec 1.2. Regge su `prref.closes_issue`.
6. ✅ `slice_of` e `depends_on` in `gestionale.md:47-56`.

### Dubbi dell'implementatore

1. **`GITHUB_TOKEN` e `GET …/parent`.** La frase regge per ogni stato diverso da 200 e 404: `github.parent` solleva `GhError` (`github.py:173-174`), `inputs_from_github` rende `None` con «lettura da GitHub non riuscita: …» (`verdict.py:149-154`), e ne esce `Evaluation(errors=…)` (`verdict.py:296`). Con un 404 però `parent` rende `None` (`github.py:169-170`) e il verdetto è rosso con `slice_not_child`, non `error`. La decisione 10 nomina tutti e due gli esiti; la pagina solo uno (rilievo M1).
2. **Quattro voci raggruppate.** Accettabile. Ho contato i casi: gli undici del brief, le righe 1-5 del lancio, il lucchetto e D11 ci sono tutti, in `limiti.md` e nella 1.2. I titoli sono uguali nelle due pagine, come vuole `test_limits_match_spec_1_2`.
3. **Sezione 10 non toccata, 6.2 e 6.4 toccate.** Tutte e due le scelte sono giuste. La sezione 10 è «Revisione finale» e C5 non la cambia; la riga 41 della tabella 20 lo dice. La decisione 7 (`open-pr`) vive in 6.4 e il punto 5 di 6.2 descrive l'esito di `approve spec`: lasciarle com'erano avrebbe lasciato due frasi false.
4. **`gestionale.md` ritoccata.** La frase regge per il caso principale: `slice_info` rende `None` senza `slice_plan:` (`slicing.py:591-593`), e la chiave la scrive `plan_slices` insieme alle voci. Manca il secondo modo in cui la chiave nasce, il piano ricostruito da `adopt` (rilievo M2).

### Non verificabile dal diff

- ⚠️ I fatti su GitHub vero (403 o 404 del `GITHUB_TOKEN` su `…/parent`, `Closes` su una sotto-issue) restano a C6, come dichiarato.

## Punti di forza

- Le frasi delle pagine d'uso sulle fette reggono quasi tutte, controllate una per una su `slicing.py`, `slicegh.py`, `start.py`, `adopt.py`, `openpr.py`, `l2acts.py`, `boards.py`, `board_cli.py`, `ghops.close_parent`, `evaluate.py`, `verdict.py`, `github.py`, `snapshot.py`, `specdoc.py`.
- I messaggi citati tra backtick sono quelli del codice, parola per parola (`start.py:30`, `:420-431`, `openpr.py:212-214`, `:282-291`, `l2acts.py:163-170`, `:187-204`, `board_cli.py:398`, `:435`).
- L'esempio di `bacheche.md` dà alla prova le dipendenze che la pagina dice: fetta 4 senza annotazione → solo la fetta 1.
- `(dopo il rilascio)` e `(REST)` restano nel titolo, `( Dopo 1,3 )` è un'annotazione, `1.` ripetuto, la fetta 1 con un'annotazione e la riga senza titolo sono rifiutati: come scritto.
- I costi sono detti con i numeri (scritte per fetta, un secondo tra le scritte, tre svuotamenti).
- Vincoli rispettati: toccato solo `spec-adversary.md` tra gli agenti e solo la sua voce delle fette, `skills/setup` intatta, nessun em dash nelle righe aggiunte, oggetto e `Co-Authored-By` del commit a posto.
- Evidenze leggibili: RED con 13 sotto-test falliti, GREEN 16 test su 3.11 e 3.13 (anche dopo il ritocco), suite `exit 0` con 5324 test sui due interpreti, senza avvisi.

## Rilievi

### Critical

Nessuno.

### Important

**I1. Spec del nucleo, 18.1: il campo `slice` non è «solo nella PR della fetta 1».**
- Dove: `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:2344` («vale `{"issue": S1, "parent": N, "k": 1, "n": n}` solo nella PR della fetta 1 con il bersaglio `ready` (6.4), altrimenti `null`»). Stessa imprecisione in 6.4, riga 777: «`ready` scrive `Closes #S1` e il campo `slice`».
- Cosa fa il codice: `openpr.py:527-528` scrive `slice` per ogni bersaglio `ready`, e `slicing.pr_target` rende `ready` anche per una fetta k > 1 con la madre nota, con `issue` = Sk, `parent` = N, `k`, `n` (`slicing.py:466-471`). È la decisione 7: «per una fetta k > 1 … con `slice` = `{"issue": Sk, "parent": N, "k": k, "n": n}` quando `slice_of:` conosce la madre».
- Perché conta: la 18.1 è il contratto del blocco JSON. Chi lo legge (C6, un gestionale) si aspetta `null` nelle PR delle fette dalla 2 in poi e trova un oggetto.
- Correzione: in 18.1 «vale `{"issue", "parent", "k", "n"}` con il bersaglio `ready`: nella PR della fetta 1 (`issue` S1, `k` 1) e nella PR di una fetta k > 1 con la madre nota (`issue` Sk); altrimenti `null`». In 6.4 «`ready` scrive `Closes` della sotto-issue (S1 per la fetta 1, Sk per le altre) e il campo `slice`».

### Minor

- **M1.** `limiti.md:155` e spec 1.2: se `…/parent` risponde 404 al `GITHUB_TOKEN`, il verdetto è rosso con `slice_not_child`, non `error` (`github.py:169-170`, `evaluate.py:753-755`). Aggiungere l'altro esito.
- **M2.** `gestionale.md:52`: la madre ha `slice_of` anche con il piano ricostruito da `adopt` (`slicing.record_plan_from_github`), non solo «quando tollgate ne ha messo in coda le sotto-issue». La riga 54 («`null` fuori dalle fette») non dice che un lavoro grande con le bacheche spente ha `null`.
- **M3.** `bacheche.md:596` («Cosa esce dalla macchina e cosa no») non nomina il titolo della fetta, primo testo della spec che va su GitHub. La riga 164 dice ancora «L'unico testo che può fermare il filtro è il nome del repo» e si corregge solo nella frase dopo.
- **M4.** `limiti.md:131-137`: tra i casi della madre aperta manca la fetta avviata senza `--spec`. Non prende `slice_of:` (`start.py:584-585`), quindi al suo merge non parte `parent_close`. La pagina la nomina solo per le dipendenze (riga 143). Non era nel brief.
- **M5.** `limiti.md:147`: «Riapprovare la spec da una fetta non crea fette nuove» senza il costo della decisione 16 (la madre si chiude al vecchio n).
- **M6.** `bacheche.md:261`: una sotto-issue scritta a mano conta per le dipendenze solo se l'autore è il proprietario del repo (`slicegh.py:63`). `limiti.md:147` lo dice, questa riga no.
- **M7.** Piano principale, riga 179 (S22): le altre voci della sezione 8 hanno la nota «chiusa da C5», questa no (decisione 12: nessun codice, la pagina lo dice).
- **M8.** Spec 6.2, punto 5 (riga 460): il rimando «(5)» è ripetuto due volte nella stessa frase.

## Valutazione

**Qualità del task:** Da correggere.

**Motivo:** le pagine d'uso e quasi tutta la revisione 41 reggono sul codice, ma la 18.1 (e una frase della 6.4) dice che `slice` vale `null` fuori dalla fetta 1, mentre il codice e la decisione 7 lo scrivono anche per le fette k > 1 con la madre nota. È una correzione di due frasi; i Minor si possono fare nello stesso giro.
