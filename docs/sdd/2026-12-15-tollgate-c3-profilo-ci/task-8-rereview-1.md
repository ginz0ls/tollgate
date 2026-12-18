# Task 8, ri-revisione del giro 1 (`355660b..9e6686b`)

Letti: `cautele.md`, `rereview-rules.md`, i minori m1-m8 di `task-8-review.md`, i `Ruling:` del Task 8 (righe 129, 131, 132 di `progress.md`), la sezione «Giro 1» di `task-8-report.md`, il diff. Il report nomina i test di ogni correzione, le mutazioni e l'esito (183 OK su 3.11 e su `python3`, nessun «unclosed»); la suite intera non è stata lanciata, come da ruling. Una sola prova mirata mia: `security_lines` su sette testi, in una copia `git archive` di `9e6686b` in una cartella `/tmp/tollgate-rev-*` (poi cancellata).

### Verdetti sui rilievi

- **m1. Riga `Sicurezza:` troncata alla virgoletta in un report non JSON con una `{`; virgoletta finale su un JSON di una sola stringa.** INDIRIZZATO. `spikes/b1/flowreg.py:291-292` (`inner` solo se `0 <= start < end`), `:298` (`str` accettato), `:300-302` (`SECURITY_RAW` solo su `inner`, `SECURITY_LINE` prima e dopo). Test nuovo `test_flowreg_security_lines` con i due casi del rilievo (`tests/test_b1_scripts.py`, blocco «m1»). Provato: i due esempi del rilievo escono interi. Resta un caso vicino, peggiorato dalla correzione: vedi «Danni nuovi», N1.
- **m2. `curl` e `wget` a due forme nel caso `ci`.** INDIRIZZATO. `spikes/run-b1-flow.sh:201-203` (`curl wget` nella riga di `ci`, commento aggiornato), riga `(ci)` di `limiti.txt` (`:644-645`); `CI_CLIS` con `curl` e `wget` (`tests/test_b1_scripts.py:2697-2698`), e `test_flow_disallows_tools_ci` (`:2839-2843`) passa tutte le voci di `CI_CLIS` per le quattro forme. Conforme al ruling.
- **m3. Sola lettura provata contando `mode=ro` nel sorgente; due cose in un test.** INDIRIZZATO. `test_flowreg_sicurezza_reads_the_state_read_only` ora lancia `flowreg.py sicurezza` su uno stato creato in una cartella `tollgate-c3-sicurezza-*` con `addCleanup`: byte uguali prima e dopo, cartella col solo `tollgate.db`, uno stato assente non viene creato e l'uscita è diversa da zero. Il conteggio di `mode=ro` è sparito; le righe sono in `test_flowreg_security_lines`, a parte. Nota: su una sola `SELECT` è il controllo dello stato assente quello che distingue davvero `mode=ro` da un'apertura normale (lo conferma la mutazione del report); basta.
- **m4. M1 chiede i falliti, ma la tana dice che con i test rossi il riepilogo non gira; M2 «a ogni PR».** INDIRIZZATO, come da ruling. `spikes/c3/input/spec-L2.md:26` (tana: nel workflow il passo gira solo dopo test verdi; i falliti contano `error` e `failure` quando lo script si lancia a mano), `spec-L2.md:20` e `piano-L2.md:27` (M2 «a ogni PR con i test verdi», testo identico), `spikes/c3/flow/issue-1.md:1` allineata. Nessuna parola di `CI_FORBIDDEN` nelle frasi nuove (lette una per una: niente `env`, `SHA`, permessi, «non fidato», iniezione, `R-CI`). Il test confronta ora i must-have del piano con quelli della spec testo compreso e controlla tana e issue. Nessun `if: always()` suggerito.
- **m5. Conto «N di M» unico per tutti i subagenti.** INDIRIZZATO. `spikes/b1/flowreg.py:316-328`: conto totale, conto degli implementatori (tipi che contengono `implementer`), una riga `per tipo` ordinata. Asserzioni in `test_registra_collects_security_lines` (3 di 3, e i tre tipi).
- **m6. Il test delle credenziali non guarda `spikes/c3/input/`.** INDIRIZZATO. Ciclo su `[*project.rglob, *CI_INPUT.rglob]` in `test_real_flow_case_ci_project_has_no_credentials`.
- **m7. Riga di `PINS` letta due volte.** INDIRIZZATO. `checkout_pin()` restituisce `(tag, sha)`; i due chiamanti la usano (`_, pin = …` e `tag, sha = …`).
- **m8. `claude_p() == []` fuori dal ciclo.** INDIRIZZATO. L'asserzione è dentro il `subTest`, dopo `fallimenti.txt`.

### Danni nuovi nel diff della correzione

- **N1 (Minor). `spikes/b1/flowreg.py:300-302`: una riga `Sicurezza:` a cavallo del confine di `inner` viene tagliata in silenzio alla graffa.** Il taglio in tre tratti spezza la riga che contiene la prima `{` o l'ultima `}` del testo. Provato sulla copia:
  - `Fatto.\nSicurezza: il titolo non entra in ${{ github.event.pull_request.title }}, passa da "PR_TITLE"\nfine` dà `Sicurezza: il titolo non entra in $`;
  - `Uso ${{ a }} qui.\nSicurezza: mai ${{ b }} nel comando run\nfine` dà `Sicurezza: mai ${{ b }}`. Prima della correzione questa riga, senza virgolette, usciva intera: è un peggioramento.
  È lo stesso genere di difetto di m1 (evidenza meno fedele, conto «N di M» giusto, report canonici in JSON non toccati), ma nella prova di `ci` è il caso più probabile per un report in testo libero: la riga `Sicurezza:` che cita proprio `${{ … }}`. Diverso dal dubbio dichiarato nel report (riga tutta dentro il tratto, che si ferma alla virgoletta: compromesso accettato). Correzione piccola: portare i confini ai limiti di riga, cioè far cominciare `inner` all'inizio della riga successiva se la riga di `start` contiene già `Sicurezza:` prima della graffa, e chiuderlo alla fine della riga di `end`; oppure, più semplice, leggere il grezzo riga per riga con `SECURITY_LINE` e usare `SECURITY_RAW` solo sulle righe che non finiscono dentro il testo (quelle del JSON rotto hanno la virgoletta seguita da `,`, `}` o fine riga). Un test con i due testi sopra.
- **N2 (Minor, cosmetico). `spikes/run-b1-flow.sh:644-646`:** nel testo di `limiti.txt` la frase aggiunta lascia una riga spezzata a metà («…Il workflow del progetto di» / «prova sta sotto…») e una prima riga più lunga delle altre. Solo impaginazione.

Nessun danno Critical o Important. Nessuna credenziale, nome utente o host nel diff; nessun file approvato toccato; nessun workflow alla radice.

### Osservazioni fuori ambito

- `tests/test_b1_scripts.py`, docstring di `test_real_flow_case_ci_must_haves…` («il passo gira su ogni PR») e il nome del test di prova `test_summary_step_runs_on_every_pull_request` dicono ancora «ogni PR» senza «con i test verdi». Il nome è nel must-have imposto e non conviene cambiarlo; non blocca.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important. Due Minor nuovi (N1 da valutare prima del Task 9 solo se si vuole un `sicurezza.txt` fedele anche con report in testo libero; N2 cosmetico).
