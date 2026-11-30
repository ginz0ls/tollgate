# Task 5 — giro di correzione 1

La revisione (`task-5-review.md`, in questa cartella: leggila per intero, «Rilievi» e «Per il Task 6») ha un rilievo **Important** e otto minori. Per ognuno prima un test che fallisce, poi la correzione.

## Important (da correggere)

**I-1. In GraphQL il 500 dopo la scrittura (e il limite, e `api_flaky`) non si può puntare su una mutazione: lo consuma la lettura che la precede** (`tests/fakegh.py:1457`, `:1274`). Accetta anche la chiave con il nome dell'operazione, più specifica e guardata per prima: `"POST graphql <NomeOperazione>"` (per esempio `"POST graphql CreateProject"`), per `api_500_after`, `api_rate_limit` e `api_flaky`; la chiave `"POST graphql"` resta e vale per ogni documento. Test in `tests/test_fakegh.py`: guasto su `POST graphql CreateProject` → `FindProject` riesce, `CreateProject` è applicata nei dati e risponde 500 (una sola volta); lo stesso per `AddDraft` e `CreateField`; il limite su una sola operazione lascia passare le altre; `api_flaky` per operazione resta «prima della scrittura».

## Minori da correggere nello stesso giro (decisione del controller: stesso file, stessa corsa)

- M-1. Un test diretto di `fakegh._page` importato: 30 senza `per_page`, 100 con `per_page=500`, pagina oltre la fine vuota, esattamente 100 elementi (seconda pagina vuota).
- M-2. `-XPOST` attaccato riconosciuto come `-X POST`.
- M-3. Il commento sui cursori dice ciò che il codice fa, oppure il codice ricorda i cursori dati (scegli la più semplice e dillo).
- M-4. Il 404 per una scrittura in un repo pubblico senza `repo` etichettato «supposto» nel commento.
- M-5, M-8. La docstring dei dati dice: `api_rate_limit` vale finché sta nei dati (non si consuma), mentre `api_500_after` è un contatore; una voce di `api_rate_limit` senza `retry_after`, `remaining` o un `message` col limite secondario dà una risposta che `classify` chiama `transient`.
- M-6. Dato facoltativo `board_viewer` (login e id del `Viewer` per il client `board`, diverso da quello dell'agente quando è dato): così un'operazione che confronta l'autore con il `viewer` del client sbagliato si vede. Senza il dato tutto resta com'è. Un test.
- M-7. La docstring dice che `api --paginate …` (forma del gate) esce prima dei guasti nuovi.

## Come

Stesse regole di `implementer-rules.md` e delle cautele del brief (nessun `gh` vero, nessuna rete, mai niente dentro `sonda-c4/`, mai il file vero del token, nessun valore stampato, mai amend). Test mirati (`python3 -B -m unittest tests.test_fakegh tests.test_ghcli tests.test_c4_probe tests.test_board_cli tests.test_p4_ghguard`) e `python3 -B spikes/c4/probe.py controlla` (uscita 0), poi **una** corsa della suite con le tre righe vincolanti e l'uscita su `suite-task-5-fix-1.log` di questa cartella; dopo `exit 0` un commit nuovo: «tollgate C4a: fakegh, guasti per operazione GraphQL e correzioni del giro 1 di revisione», con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Aggiungi «Fix round 1» in fondo a `task-5-report.md`. Rispondi solo con Status, commit, una riga sui test, dubbi.
