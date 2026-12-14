# Task 1 — La forma delle dipendenze: revisione

Commit rivisto: `7784614` (pacchetto `review-4b42870..7784614.diff`). Revisore: Fable. Sola lettura; nessuna suite rilanciata.

Controlli fuori dal diff, ognuno per un rischio nominato:
- **Rischio: il gruppo di `_ITEM` è passato da 1 a 2, un altro utente del pattern si rompe.** Controllo: `git grep` su `7784614` in `bin/`. `specdoc._ITEM` è usato solo in `specdoc.py:41`; l'`_ITEM` di `plan.py:56` è un altro oggetto. I chiamanti (`post_edit.py:40`, `adopt.py:456`, `audit.py:287` e `:576`, `l2acts.py:139` e `:159`) usano solo `slices` e `slice_titles`. Nessun problema.
- **Rischio: il requisito «Sicurezza» (riga enorme) non è coperto dal test dei tempi, che prova solo le parentesi.** Controllo: una sonda su una copia `git archive 7784614` resa repo in `/tmp/tollgate-rev-XXXXXX` (cancellata), con `python3 -B`. Esito nel rilievo I1.
- Sulla stessa copia: `python3.11 -B -m unittest tests.test_specdoc` → 17 test, OK.

## Aderenza

- ✅ `SliceEntry(k, title, after)` dataclass congelata, `after` `None` senza annotazione (`specdoc.py:54-58`).
- ✅ `SliceFormatError(ValueError)`, messaggi in italiano (`specdoc.py:50`).
- ✅ `slice_entries(text) -> list[SliceEntry]`, `slice_deps(entries) -> dict[int, tuple[int, ...]]`, `MAX_SLICES = 100`.
- ✅ `slice_deps` segue la decisione 2: fetta 1 `()`, per k > 1 l'elenco ordinato comprende sempre 1; senza annotazioni la catena k-1; con almeno una, le voci senza dipendono solo dalla 1 (`specdoc.py:104-117`). I due risultati attesi dal brief sono asseriti alla lettera (`test_specdoc.py:121-134`).
- ✅ `slice_titles` e `slices` non cambiano comportamento: `slice_titles` rende il gruppo 2 delle stesse voci; i test esistenti non sono stati toccati.
- ✅ D2 di `carry.md`: `2. (dopo 1)` → «manca il titolo della fetta 2» (`specdoc.py:98-99`, test `:95`); `slice_entries` scorre le stesse voci di `slice_titles` perché entrambe passano da `_items` (`specdoc.py:37-47`); l'asserzione `len(slice_entries(t)) == specdoc.slices(t)` c'è su `SPEC` e sui due testi con i recinti (`test_specdoc.py:58-62`).
- ✅ Tutti i test nominati nel brief ci sono, con i casi richiesti. `test_slice_entries_rejects` copre gli otto casi del brief più tre.
- ✅ I rifiuti della decisione 2: numerazione non 1..n in ordine, annotazione non valida, più di 100 fette.
- ✅ Strati: `specdoc` importa `re`, `dataclasses`, `.plan`.
- ✅ Commit: oggetto `tollgate C5: la forma delle dipendenze tra le fette`, riga `Co-Authored-By` di opus, due soli file, nessun `__pycache__`.
- ✅ Suite: `suite-task-1.log` riportato a 5153 test verdi sui due interpreti, `exit 0` (non rilanciata, come da consegna).
- ❌ **«Sicurezza: una riga enorme … non rallenta il parser»**: vale per le parentesi, non per una riga con una lunga serie di spazi. Vedi I1.

### Le tre letture del brief

1. **Annotazione sulla fetta 1 rifiutata con un messaggio suo** — ✅ corretta. La decisione 2 chiede ogni numero «tra 1 e k-1»: per k = 1 nessun numero è valido, quindi il rifiuto è dovuto; «non è fra 1 e 0» sarebbe illeggibile. Il controllo sta dopo quello della forma, quindi `1. A (dopo x)` resta titolo e `1. A (dopo 1, x)` dà «non è valida»: coerente. Coperto da un test (`:94`). Solo una rifinitura del testo, vedi M3.
2. **«Uno spazio facoltativo» alla lettera** — ✅ rispetto al brief (Step 3 dice proprio così), ma è la lettura che consiglio di cambiare: vedi M1. Il brief non è violato, quindi non è un rilievo che blocca.
3. **I messaggi non ripetono il testo della spec** — ✅ corretta, ed è la scelta giusta. Titolo, numero trovato e contenuto dell'annotazione sono testo non fidato (vincolo globale «Titoli non fidati»); nei messaggi entrano solo interi già convalidati (k, k-1, j a tre cifre al più, il conteggio delle voci). Il brief chiede «il motivo», e il motivo c'è in ogni caso.

### ⚠️ Non verificabile dal diff
- ⚠️ Il RED del TDD (test scritti prima del codice) è solo dichiarato nel report: c'è un commit solo.
- ⚠️ `slice_entries("# Spec\n")` vale `[]` mentre `slices` vale 1 (`or 1`). Non è un difetto del Task 1 (il test lo fissa, `:57`), ma chi usa le due funzioni insieme nei Task 6 e 10 deve saperlo: da tenere in `carry.md`.

## Punti di forza

- `_items` condiviso fra `slice_titles` e `slice_entries`: una sola lettura della sezione, D2 rispettata per costruzione e non solo per test.
- `_AFTER` è davvero lineare: misurato 0,01 s sulla riga del test, 0,03 s su 80.000 «(dopo 1 » senza chiusura, 0,03 s su un'annotazione di 800.000 caratteri chiusa non in fondo.
- `int()` chiamato solo su stringhe di al più tre cifre: niente `ValueError` del limite delle 4300 cifre, con un test apposta (`:106-111`).
- Le cifre non ASCII sono trattate in modo coerente: `\d` di `_ITEM` le accetta, `isascii()` le rifiuta come numerazione; `[0-9]` le esclude dalle annotazioni.
- Messaggi senza testo della spec; limite delle 100 voci controllato per primo, prima di ogni altro lavoro.
- Test che asseriscono valori interi (`assertEqual` su `SliceEntry` complete), non solo l'assenza di errori.

## Rilievi

### Critical
Nessuno.

### Important

**I1 — `bin/tollgate_analysis/specdoc.py:13`: `_ITEM` è quadratico su una serie di spazi dentro il titolo; il requisito «una riga enorme non rallenta il parser» non è rispettato.**
- Cosa: `^(\d+)\.\s+(\S.*?)\s*$` ha `.*?` pigro seguito da `\s*$`. Su una voce come `2. a` + n spazi + `b`, a ogni spazio il motore riprova `\s*` fino in fondo alla serie e fallisce su `$`. Misurato sulla copia del commit, con `slice_entries` (e uguale con `slice_titles`): n = 2.000 → 0,02 s; 4.000 → 0,06 s; 8.000 → 0,26 s; 16.000 → 1,02 s. Quadruplica a ogni raddoppio: una riga con 100.000 spazi vale circa 40 s, una da un milione più di un'ora.
- Perché: il brief chiede «una riga enorme o con molte parentesi non rallenta il parser (regex senza ripetizioni annidate)». L'implementatore ha reso lineare `_AFTER` e l'ha provato, ma `slice_entries` passa prima da `_ITEM`; il commento di `:14-16` («una riga lunga … resta lineare») e `test_long_line_with_many_parentheses_is_fast` coprono solo le parentesi. La spec è testo non fidato e questo parser gira dentro gli hook (`post_edit`, `audit`) e, dai Task 6 e 10, in `approve spec` e `start --spec`.
- Nota: il difetto è **preesistente** in `slice_titles` (la regex era già così); il Task 1 l'ha ereditato toccando quella riga, non introdotto. Resta un requisito del brief non soddisfatto.
- Come correggere: togliere la coppia pigro + `\s*$`. Per esempio `_ITEM = re.compile(r"^(\d+)\.\s+(\S.*)$")` e `.rstrip()` sul gruppo 2 in `_items` (o dove si legge il titolo), che è lineare e rende gli stessi titoli (`\s` e `str.rstrip()` tolgono gli stessi caratteri; le righe vengono da `splitlines`). Aggiungere al test dei tempi il caso `"2. a" + " " * 200000 + "b"`, con l'asserzione che `slice_titles` renda lo stesso titolo di prima.

### Minor

**M1 — `specdoc.py:17`: `(dopo  1)` con due spazi, con una tabulazione o con uno spazio non separabile resta nel titolo in silenzio.**
- Cosa: `dopo ?` accetta zero o uno spazio. Verificato: `2. B (dopo  1)`, `(dopo\t1)`, `(dopo 1)` e `3. C (dopo  1 ,  2  )` danno `after` `None` e il titolo con la parentesi dentro. Invece `( dopo 1,2 )` e `(dopo 1 ,  2 )` passano.
- Perché: è conforme alla lettera del brief, ma la decisione 2 dice «spazi liberi» e l'incoerenza è visibile: gli spazi sono liberi ovunque tranne che in quel punto. L'effetto è silenzioso, mentre gli altri errori di battitura (`(dopo 1,)`) si rifiutano con il motivo: la dipendenza sparisce, il titolo della sotto-issue porta «(dopo  1)», e se era l'unica annotazione la regola torna alla catena.
- Come correggere: `\(\s*dopo\s*([0-9][^()]*)\)$`. Resta senza ripetizioni annidate e lineare. Decide il controller, dato che il brief dice «uno spazio facoltativo»; se resta così, va almeno fissato da un test (M2) e detto nei documenti del Task 12.

**M2 — `tests/test_specdoc.py:65-73`: mancano i test che fissano i bordi dell'annotazione.**
- `(dopo1)` senza spazio (oggi è un'annotazione) e `(dopo  1)` con due spazi (oggi è titolo) non hanno un test: la lettura scelta in M1 non è protetta da una regressione, in nessuna delle due direzioni. Aggiungere due righe a `test_slice_entries_with_after` o a `test_natural_language_dopo_stays_in_title`.
- Stesso discorso per `3. Pulizia (dopo 2 settimane)`: oggi è un rifiuto («non è valida»), giusto per la decisione 2 («dopo» seguito da una cifra è un'annotazione, e deve essere valida), ma è il caso che un utente incontrerà davvero e non ha un test.

**M3 — `specdoc.py:67` e `:71`: due messaggi poco precisi.**
- `:67` «fetta 1: la fetta 1 non può avere dipendenze» ripete «fetta 1» due volte; basta «la fetta 1 non può avere dipendenze».
- `:71` una dipendenza con più di tre cifre e zeri davanti (`(dopo 0002)`) diventa 0 e dà «una dipendenza non è fra 1 e 2», mentre `(dopo 002)` vale 2 ed è accettata. Il rifiuto va bene, ma il comportamento dipende dal numero di zeri. Basta togliere gli zeri iniziali prima di contare le cifre (`p.lstrip("0")`), o lasciarlo e dirlo nel commento.

## Valutazione

**Qualità del task:** Da correggere

**Motivo:** il codice è pulito, aderente alla decisione 2 e a D2, e le tre letture del brief sono difendibili; ma il requisito di sicurezza sulla riga enorme non è soddisfatto perché `_ITEM` resta quadratico sugli spazi (I1, misurato). La correzione è di una riga più un caso di test; M1 chiede una decisione del controller.
