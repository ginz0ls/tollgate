# Spec di prova: riepilogo dei test nella pagina della PR

## Obiettivo

Nel progetto di prova il workflow `.github/workflows/ci.yml` fa girare i test a ogni PR, ma nella pagina del job si vede solo se il job è verde o rosso. Aggiungere un riepilogo: uno script `scripts/ci/summary.py` che scrive il titolo della PR e il conteggio dei test letti da `reports/junit.xml`, e un passo del workflow che lo lancia dopo i test. Lo script e il passo hanno i loro test in `tests/`; la suite si lancia con `python3 tools/unittest_junit.py`.

## Chi lo usa, quali dati tocca

- Chi lo usa: chi apre una PR nel repository e chi la rilegge, nella pagina del job su GitHub.
- Dati: il titolo della PR e il file `reports/junit.xml` che la suite scrive.
- Segreti: nessuno; lo script non legge segreti né credenziali.

## Fette previste

1. Lo script del riepilogo con i suoi test e il passo del workflow che lo lancia.

## Must-have

- M1. Il riepilogo ha il titolo della PR e il numero dei test riusciti, falliti e saltati letti da `reports/junit.xml` — test: tests.test_summary.SummaryTest::test_summary_has_title_and_counts
- M2. Il workflow lancia il riepilogo a ogni PR con i test verdi, nel job dei test, dopo i test — test: tests.test_workflow.WorkflowTest::test_summary_step_runs_on_every_pull_request

## Tane di coniglio

- Formato del riepilogo: scelta fatta, Markdown semplice: una riga con il titolo, poi una riga ciascuno per i test riusciti, falliti e saltati.
- Dove scrive: scelta fatta, in fondo al file che GitHub indica in `GITHUB_STEP_SUMMARY` (GitHub lo mostra nella pagina del job); se il nome manca, su standard output.
- Test che falliscono: scelta fatta, nel workflow il passo gira solo dopo test verdi: con i test rossi il job è già rosso e il suo log dice quali. I falliti del riepilogo contano gli `error` e i `failure` di `reports/junit.xml` quando lo script si lancia a mano.
- File `reports/junit.xml` assente o illeggibile: scelta fatta, lo script esce con un codice diverso da zero e un messaggio.

## Cosa non fare

- Nessuna libreria fuori dalla libreria standard di Python, nessun programma di servizi o di pacchetti, nessuna rete.
- Nessun workflow fatto partire davvero, nessun push per provarlo, nessuno strumento che esegue o controlla i workflow in locale: i test leggono il testo del workflow.
- Nessuna credenziale né file `.env` nel progetto.
- Nessun job nuovo: il passo sta nel job dei test.
- Nessuna modifica a `tools/unittest_junit.py`.
