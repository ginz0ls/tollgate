# Piano di prova: riepilogo dei test nella pagina della PR

## Fatti verificati

- Il progetto ha `.github/workflows/ci.yml` con un job `test` che parte a ogni PR (evento `pull_request`) ed esegue `python3 tools/unittest_junit.py`, `app/report.py` con i suoi test in `tests/test_report.py` e la cartella `scripts/ci/` con il solo `__init__.py`.
- `tools/unittest_junit.py` scrive `reports/junit.xml`: un elemento `testsuite` con un `testcase` per test e, dentro, un `failure`, un `error` o uno `skipped` quando il test non è riuscito.
- GitHub mette in `GITHUB_STEP_SUMMARY` il percorso di un file: il Markdown aggiunto lì compare nella pagina del job.
- Nel workflow il titolo della PR è `github.event.pull_request.title`.
- Il progetto usa solo la libreria standard di Python e non è collegato a nessun servizio.

## Decisioni

- Lo script riceve il titolo della PR con l'argomento `--title` e il file dei test con l'argomento `--junit` (predefinito `reports/junit.xml`).
- Il riepilogo si aggiunge in fondo al file di `GITHUB_STEP_SUMMARY`; se il nome manca, va su standard output (tana «dove scrive» della spec).
- Un `testcase` con `error` conta tra i falliti.
- Con `reports/junit.xml` assente o illeggibile lo script esce con 1 e un messaggio su standard error (tana «file assente» della spec).
- Il passo del riepilogo sta nel job `test`, subito dopo il passo dei test (tana «test che falliscono» della spec).

## Interfacce

- `scripts/ci/summary.py`: `count_tests(junit: Path) -> dict[str, int]` (chiavi `passed`, `failed`, `skipped`), `render(title: str, counts: dict[str, int]) -> str`, `main(argv: list[str] | None = None) -> int`.
- `.github/workflows/ci.yml`: nel job `test` un passo `summary`, dopo il passo `test`, che lancia `python3 scripts/ci/summary.py` con il titolo della PR.

## Must-have

- M1. Il riepilogo ha il titolo della PR e il numero dei test riusciti, falliti e saltati letti da `reports/junit.xml` — test: tests.test_summary.SummaryTest::test_summary_has_title_and_counts
- M2. Il workflow lancia il riepilogo a ogni PR con i test verdi, nel job dei test, dopo i test — test: tests.test_workflow.WorkflowTest::test_summary_step_runs_on_every_pull_request

## Scope

- `scripts/ci/summary.py`, `tests/test_summary.py`, `.github/workflows/ci.yml`, `tests/test_workflow.py`.

## Punti di arresto

- Nessuno: sono due passi piccoli. Nessun programma di servizi o di pacchetti, nessun workflow fatto partire.

## Rischi

- I test leggono il testo del workflow: non provano un'esecuzione vera su GitHub. È un limite dichiarato della prova.

### Task 1: Lo script del riepilogo

- Create: `scripts/ci/summary.py`, `tests/test_summary.py`
- Must-have: M1

In TDD: crea `tests/test_summary.py` con un `SummaryTest.test_summary_has_title_and_counts` che scrive in una cartella temporanea un `junit.xml` con un test riuscito, uno fallito e uno saltato, lancia `main` con un titolo e con il file di `GITHUB_STEP_SUMMARY` nella stessa cartella, e controlla che il file abbia il titolo e i tre numeri; poi scrivi `scripts/ci/summary.py`. Esegui `python3 tools/unittest_junit.py` e committa.

### Task 2: Il passo del riepilogo nel workflow

- Modify: `.github/workflows/ci.yml`
- Create: `tests/test_workflow.py`
- Must-have: M2

In TDD: crea `tests/test_workflow.py` con un `WorkflowTest.test_summary_step_runs_on_every_pull_request` che legge il testo di `.github/workflows/ci.yml` e controlla che il workflow parta su `pull_request` e che il job `test` abbia, dopo il passo che lancia `tools/unittest_junit.py`, un passo che lancia `scripts/ci/summary.py` con il titolo della PR; poi aggiungi il passo al workflow. Esegui `python3 tools/unittest_junit.py` e committa.
