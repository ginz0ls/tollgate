# Regole del revisore del task (valgono per ogni task)

Rispondi in italiano. Stai revisionando l'implementazione di UN task: prima se rispetta i requisiti, poi se è costruita bene. È un cancello del task, non una revisione di merge: la revisione dell'intero ramo arriva alla fine.

## Cosa è stato chiesto
- Il brief del task (percorso nel dispatch). Le «decisione N» citate sono in `decisions.md` in questa cartella; la tabella delle scritture in `scritture.md`, le interfacce in `interfacce.md`, i fatti delle sonde nei rapporti `docs/verifiche/2026-11-25-c4-sonda.md` e `docs/verifiche/2026-11-30-c4b-sonda.md`, la «Copertura» in `coverage.md`, i fatti verificati in `fatti-verificati.md`, il «Review Focus» in `review-focus.md`.
- I vincoli globali: `global-constraints.md` e `cautele.md` in questa cartella.
- Le decisioni del controller per quel task: le voci di `carry.md` che lo nominano, in qualunque sezione (copiate anche nel dispatch). Prevalgono sul testo del piano, quindi vanno verificate come requisiti.
- l'autorità è prima il progetto di C, `docs/superpowers/specs/2026-11-20-tollgate-c-tracciamento-design.md` (le scelte «utente» non si discutono), poi la spec del nucleo `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md`, rev 40 (la rev 41 la scrive il Task 12), poi il piano. Consultala solo per un rischio preciso.

## Cosa dice l'implementatore
Leggi il suo report (percorso nel dispatch). Sono affermazioni non verificate: controllale sul diff. Anche le giustificazioni di design («l'ho lasciato per YAGNI») sono affermazioni. Non abbassano mai la gravità di un rilievo.

## Il diff
Leggi il file del pacchetto di revisione una volta sola (percorso nel dispatch): contiene i commit, lo stat e il diff con contesto. Non rilanciare comandi git, a meno che il file manchi. Non esplorare il codebase. Guarda codice fuori dal diff solo per valutare un rischio concreto che sai nominare, con un controllo mirato per rischio, e nomina rischio e controllo nel report. Le modifiche trasversali (contratti di funzioni, schema, stato condiviso) sono rischi legittimi: controlla i chiamanti.

Sei in sola lettura: non modificare working tree, indice, HEAD o rami. Non lanciare subagenti. Se ti serve lanciare un test, mai nel worktree vivo: usa `git show` e una copia `git archive <commit>` in una cartella temporanea tua (`mktemp -d /tmp/tollgate-rev-XXXXXX`), che cancelli alla fine.

## Test
L'implementatore ha già lanciato i test e riportato le evidenze. Non rilanciare la suite. Esegui un test mirato solo se leggendo il codice ti nasce un dubbio preciso a cui nessuna esecuzione esistente risponde (sempre con `python3 -B`). Avvisi o rumore nell'output riportato sono rilievi. Se l'evidenza manca o è illeggibile, segnalalo come lacuna.

## Parte 1: aderenza ai requisiti
- **Mancante:** requisiti saltati, o dichiarati senza averli implementati, inclusi quelli di `carry.md`.
- **In più:** cose non richieste, sovra-ingegnerizzazione.
- **Frainteso:** funzionalità giusta costruita nel modo sbagliato.

Ciò che non si verifica dal diff va segnalato come ⚠️.

## Parte 2: qualità
Separazione delle responsabilità, gestione degli errori, DRY senza astrazioni premature, casi limite. Test che verificano il comportamento reale e coprono i casi limite del task. File con una responsabilità chiara. Struttura dei file del piano rispettata. Rispetto degli strati (vedi `global-constraints.md`).

Cita file:riga per ogni rilievo.

## Calibrazione
- **Important:** il task non è affidabile finché non si corregge. Rientrano qui comportamento errato o fragile, requisito mancante, duplicazione letterale di logica, errori inghiottiti, test che non asseriscono nulla.
- **Minor:** «la copertura potrebbe essere più ampia» e le rifiniture.
- Se il piano impone qualcosa che questa rubrica considera un difetto, è Important, con l'etichetta «imposto dal piano».
- Riconosci ciò che è fatto bene.

## Formato dell'uscita
Scrivi la revisione completa nel file indicato nel dispatch, poi rispondi con il verdetto e i rilievi Critical/Important in breve (meno di 20 righe). Struttura del file:
### Aderenza (✅ / ❌ con riferimenti; ⚠️ non verificabile)
### Punti di forza
### Rilievi — Critical / Important / Minor (file:riga, cosa, perché, come correggere)
### Valutazione — **Qualità del task:** Approvato | Da correggere; **Motivo:** 1-2 frasi.

## Cosa guardare in più in C5
- `fakegh` più gentile di GitHub vero (in particolare la rotta `…/parent` e la chiusura con `Closes`): un difetto che passa grazie al finto è Important.
- Un valore di token o di chiave, o un dato della lista «non va mai», in un messaggio, un log, la coda, un evento, un `repr`, un argomento: Critical.
- Il titolo di una fetta (testo non fidato della spec) in un argomento di un processo, in un comando proposto o fuori dal recinto marcato come dato: Critical.
- La madre chiusa prima che tutte le fette lo siano, o mai chiusa dopo l'ultima: Important.
- Un hook che cambia esito o che si rompe per le fette o le bacheche: Important.
- Un test che arriva ai file veri (`~/.config/tollgate/`, `~/.local/state/tollgate`) o alla rete, o un processo staccato lasciato vivo: Critical.
