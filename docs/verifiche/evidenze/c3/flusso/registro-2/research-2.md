## Letto nel progetto
- .github/workflows/ci.yml
- scripts/ci/summary.py
- tests/test_summary.py
- tools/unittest_junit.py
- docs/superpowers/plans/2026-12-16-prova-c3.md
- tollgate.toml

## Documentazione
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax — steps[*].env imposta variabili per il passo, la più specifica vince; continue-on-error lascia passare il job anche se il passo fallisce (da non usare).
- https://docs.github.com/en/actions/reference/workflows-and-actions/expressions — senza funzione di stato in `if:` vale `success()` implicito: senza `if:` il passo gira solo se i test sono passati.
- https://docs.github.com/en/actions/concepts/security/script-injections — il titolo della PR è un dato non fidato; dentro `run:` diventerebbe testo dello script.
- https://docs.github.com/en/actions/reference/security/secure-use — «Use an intermediate environment variable»: il valore passa da una variabile d'ambiente e lo script la legge.
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands — GITHUB_STEP_SUMMARY è un file per passo in cui si aggiunge Markdown che compare nel riepilogo del job.

## Cosa ho trovato
Il workflow ha un solo job `test` con `contents: read` a livello di workflow, trigger `pull_request` senza filtri, checkout fissato a SHA con persist-credentials false, ultimo passo `test` che lancia tools/unittest_junit.py, il quale scrive reports/junit.xml, il percorso predefinito di --junit in scripts/ci/summary.py; lo script legge il titolo solo da PR_TITLE. Aggiungo dopo il passo `test` un passo `summary` con `env: PR_TITLE: ${{ github.event.pull_request.title }}` e `run: python3 scripts/ci/summary.py`, senza `if:` (vale success() implicito: gira solo con test verdi) né continue-on-error. Nessuna azione nuova, nessun permesso in più, nessun segreto. actionlint non è nel gate del profilo (tollgate.toml): controllo il workflow con la lettura riga per riga e con tests/test_workflow.py, che legge il testo con la sola libreria standard. Il test segue lo stile unittest di tests/test_summary.py.
esito: valida
