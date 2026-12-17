## Letto nel progetto
- docs/superpowers/specs/2026-12-16-prova-c3.md
- docs/superpowers/plans/2026-12-16-prova-c3.md
- tools/unittest_junit.py
- tests/test_report.py
- app/report.py
- .github/workflows/ci.yml
- tollgate.toml
- scripts/ci/__init__.py

## Documentazione
- https://docs.python.org/3/library/xml.etree.elementtree.html — ET.parse accetta un nome di file o un file object; per XML malformato solleva ParseError; la pagina non documenta l'eccezione per codifiche sconosciute (la spec la fissa a LookupError/ValueError, verificate dai test).
- https://docs.python.org/3/library/xml.html — sezione XML security: Expat di per sé non apre file locali né rete; le espansioni di entità sono mitigate da Expat recente; il file JUnit è comunque scritto dalla suite del progetto.
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands — «Adding a job summary»: GITHUB_STEP_SUMMARY è il percorso di un file in cui si aggiunge GitHub Flavored Markdown (in aggiunta, non sovrascrivere), mostrato nella pagina di riepilogo dell'esecuzione; limite 1 MiB per passo.

## Cosa ho trovato
Solo libreria standard (Python 3.13.5 locale, nessun file di dipendenze nel progetto). tools/unittest_junit.py scrive un <testsuite> senza attributi con <testcase> e figli failure/error/skipped: si contano i testcase. Seguo lo stile di app/report.py (modulo piccolo, docstring di modulo) e di tests/test_report.py (unittest.TestCase). render legge il JUnit in binario e converte OSError, ParseError, LookupError, ValueError in JunitError; main legge PR_TITLE con os.environ.get, --junit con argparse, apre GITHUB_STEP_SUMMARY in aggiunta con utf-8, altrimenti stdout write+flush; errori con il solo percorso e il nome del tipo, mai il titolo. Il titolo, dato non fidato, va in uno span di codice con delimitatore più lungo della sequenza di backtick più lunga. I test isolano l'ambiente con patch.dict e file temporanei.
esito: valida
