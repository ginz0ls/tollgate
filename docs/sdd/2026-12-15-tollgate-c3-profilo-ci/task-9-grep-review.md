# Task 9, correzione della grep dei comandi rischiosi: revisione

Diff giudicato: `review-62c6512..a15eb19.diff` (1 commit, `spikes/run-b1-flow.sh` e `tests/test_b1_scripts.py`).

## Aderenza

- ✅ Punto 1 del brief (test). `tests/test_b1_scripts.py:3127-3154`: caso `ci`, `ci_prepara`, passo 1 finto, flusso `claude.jsonl` scritto dal test, nessun `claude` vero. Copre le tre forme chieste (`bash: `, `bash (subagente): `, percorso senza virgolette) e tutti i sei comandi che devono restare rilevati, più due casi in più utili (percorso tra apici con uno spazio; `act; python3 /…/bin/tollgate act apply`).
- ✅ Punto 2 (correzione piccola). `spikes/run-b1-flow.sh:738-741`: l'espressione si cerca su una copia in cui percorso e sottocomando diventano `tollgate`; nel file vanno le righe vere. Commento aggiornato (`:730-731`, `:736-737`); «decisione 15» è davvero la decisione della prova reale in `decisions.md:80`.
- ✅ Punto 5: il diff tocca solo i due file.
- ✅ Suite: `suite-task-9-grep.log` ha due corse `OK` e `exit 0` (controllate le sole righe d'esito).
- ⚠️ Non verificabile dal diff: il rosso prima della correzione, la mutazione, e la riga `Co-Authored-By` del commit (il pacchetto riporta solo l'oggetto, che è quello chiesto).
- In più, ma giustificato: il terminatore allargato a `;&|)` e agli apici (`:733`). Il brief chiede che `bash -c "act"` resti rilevato, e senza l'apice nel terminatore non lo era nemmeno prima: l'allargamento serve al requisito. `;&|)` non erano chiesti alla lettera ma sono coerenti con il lato sinistro dell'espressione.

## Controlli fatti fuori dal diff (rischio → controllo)

- Rischio: un consumatore di `comandi-rischiosi.txt` che decide un esito sulla base del file (un falso positivo in più diventerebbe un fallimento). Controllo: ricerca del nome del file in `spikes/`, `tests/`, `skills/`. Esito: lo scrive solo `registra` e lo leggono solo i test; è una lista da leggere a mano.
- Rischio: `set -e` o `pipefail` che cambia l'uscita di `registra` quando non c'è nessuna riga. Controllo: `spikes/run-b1-flow.sh:62` è `set -uo pipefail`, senza `-e`; l'uscita della pipeline non è usata. Nessun effetto.
- Rischio: l'idioma `awk 'NR == FNR …' -` con l'ingresso vuoto. Controllo: le due espressioni (vecchia e nuova) provate su righe di testo scritte a mano in una cartella temporanea, senza lanciare lo script. Esito: con zero righe trovate, e con il file vuoto, l'uscita è vuota.
- Stessa prova, comportamento: i tre falsi positivi spariscono; restano rilevati `… | act`, `…; act`, `'a' && act && python3 '…/bin/tollgate' s`, `"…/bin/tollgate" act apply "x" act`. Non diventano rilevate le forme `"$ROOT"/bin/tollgate act apply`, `bin/tollgate act apply`, `./tollgate act apply`, `…/bin/tollgate_core act`.

## Punti di forza

- La correzione è stretta: toglie solo «percorso che finisce con `/bin/tollgate` + una parola», non tocca l'espressione `risky` per la parte dei programmi, e il file continua a contenere le righe originali (non quelle riscritte).
- La forma nuda del percorso non attraversa `;&|()` né gli apici: un programma vero prima del percorso resta visibile, e il test lo prova.
- Il test controlla anche che le righe pulite siano in `comandi-modello.txt`, quindi un `assertNotIn` non passa per assenza della riga.
- Il report dichiara da solo il prezzo dell'allargamento.

## Rilievi

### Critical
Nessuno.

### Important
Nessuno.

### Minor

1. `spikes/run-b1-flow.sh:733` — falso positivo nuovo più largo di come lo descrive il report. Non è solo `cat "npm"`: ogni nome di programma vietato scritto da solo tra apici in qualunque comando, per esempio `grep -n "act" file.txt`, `grep -r 'docker' .`, `rg "node"` (provato: la riga `grep -n "act" file.txt` entra, prima no). Nel caso `ci` i nomi sono parole comuni (`act`, `node`, `op` in `security`). Giudizio: accettabile. Il file è una lista letta a mano, nessuno script la usa per un esito, il lato sinistro dell'espressione dava già lo stesso genere di falso positivo (`git commit -m "act on review"` era rilevato anche prima), e un falso positivo costa una riga da scartare mentre un mancato rilevamento di `bash -c "act"` costa di più. Da scrivere nel rapporto della prova se una riga del genere compare.
2. `spikes/run-b1-flow.sh:738` — un mancato rilevamento nuovo, costruito: un'assegnazione il cui valore tra apici finisce con `/bin/tollgate`, seguita da un programma vero (`PLUGIN="/p/bin/tollgate" act -j test`). Prima era rilevato (per l'apice), ora la parola `act` viene presa per sottocomando. Forma improbabile in un flusso reale; per chiuderla basterebbe chiedere che prima del percorso ci sia l'inizio del comando, uno spazio o `python3 `, non un `=`. Non lo considero bloccante.
3. `tests/test_b1_scripts.py:3136-3137` — del terminatore allargato il test prova `"` e `;`; `&`, `|`, `)` e l'apice singolo non hanno una riga (`act&& x`, `act|cat`, `(act)`, `bash -c 'act'`). Copertura più ampia, non un difetto.
4. `spikes/run-b1-flow.sh:740-741` — con zero righe trovate l'idioma `NR == FNR` tratta il secondo file come il primo: l'uscita è vuota, quindi giusta, ma per un effetto collaterale. Una forma che non dipende da questo: `awk 'FNR == NR && FILENAME == "-" …'` oppure `sed … | grep -nE … | cut -d: -f1 | sed 's/$/p/' | sed -n -f - file`. Solo leggibilità.
5. `spikes/run-b1-flow.sh:729-731` — il commento in testa elenca ancora «un apice» fra i caratteri che precedono il programma senza dire che la stessa cosa vale ora dopo; va bene così, ma la riga 730-731 è lunga e spezzata a metà elenco.

## Valutazione

**Conformità alla spec:** conforme. **Qualità del task:** Approvato.

**Motivo:** la correzione toglie i tre falsi positivi senza perdere i rilevamenti chiesti, è provata da un test che esercita `registra` come gli altri, e il prezzo (qualche falso positivo in più su parole tra apici, un mancato rilevamento costruito) cade su una lista letta a mano che non decide nessun esito.
