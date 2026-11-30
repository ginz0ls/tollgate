# Task 11 — giro di correzione 1 (con la corsa unica e i due commit)

La revisione (`task-11-review.md`, in questa cartella: leggila per intero; ogni rilievo ha il documento, la riga, la frase sbagliata, il fatto del codice e la frase giusta) non ha rilievi Critical; ha due **Important** e dodici minori. Tutti da correggere in questo giro, sui tre documenti (S = spec del nucleo, P = piano principale, più il progetto di C dove serve).

## Important
- **I1. S:880 (7.4):** la frase sui resti delle scritture interrotte promette più del codice. Sostituiscila con la frase giusta del revisore, spostata nel punto «Letture con `Read` e `Grep`».
- **I2. P:171-180 («Da C4a, per C4b»):** aggiungi la voce «`kick` legge il token nel processo dell'hook», con la frase del revisore.

## Minori (tutti)
m1 (S2 e S3 senza chiamate, S15 fermato a metà: in S:2220 e dove si dice «persi»), m2 (S:820, costo con la cartella collegata), m3 (S:879), m4 (S:1355, parentesi di `read`), m5 («chiamato solo da `ghdrain`» in S:1672 e P:51), m6 (S:267, «l'utente o il coordinatore»), m7 (i tre dettagli di `ghcli`: nessun confine a sinistra nella forma dei token; `Secret` vuoto rifiutato; come si calcola `retry_after_s`), m8 (la sostituzione aggiorna `work`; un campo di un altro tipo è `rejected`; il tetto `MAX_PAGES`), m9 (S:2211, fonti), m10 (P:179), m11 (una voce in più sotto «Da C4a, per C4b»: dal checkout di sviluppo solo `board token …` non crea né migra il DB), m12 (S:33). Ogni frase nuova si controlla sul codice prima di scriverla.

## Poi: la corsa unica e i due commit (decisione del controller)

Nel worktree ci sono già, non committate, le correzioni del giro 1 del **Task 10** (un altro implementatore le ha scritte e provate con i test mirati; l'elenco dei suoi file è in fondo a `task-10-report.md`, «Fix round 1»). Non toccarle e non rivederle. Tu:
1. fai le tue correzioni e lancia `python3 -B -m unittest tests.test_docs`;
2. lancia **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-10-11-fix-1.log` di questa cartella; mentre gira non modificare niente;
3. dopo `exit 0`, **due commit nuovi, in quest'ordine** (mai amend, mai `--no-verify`), ognuno con in fondo, dopo una riga vuota, `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`:
   - primo, con **solo** i file del Task 10 (quelli elencati in «Fix round 1» di `task-10-report.md`: controlla con `git status --short` che siano proprio quelli): «tollgate C4a: pagina d'uso delle bacheche, limiti detti com'è nel codice e correzioni del giro 1 di revisione»;
   - secondo, con **solo** i tuoi (`docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md`, `docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md`, e `docs/uso/limiti.md` se lo tocchi): «tollgate C4a: spec rev 38, progetto di C e piano principale, correzioni del giro 1 di revisione»;
   - alla fine `git status --short` deve essere vuoto;
4. con un `exit` diverso da 0: leggi le ultime righe; se il rosso viene da un file del Task 10, **non correggerlo tu**: fermati e riporta BLOCKED con il nome del test e l'errore.
5. Aggiungi «Fix round 1» in fondo a `task-11-report.md` e rispondi solo con: Status, i due commit (SHA corto e oggetto), una riga sui test, dubbi.

Stesse cautele del brief: niente dati della macchina o dell'account nei documenti; mai `bin/tollgate` con lo stato vero; mai il file vero del token; le frasi «utente» del progetto di C non si riscrivono.
