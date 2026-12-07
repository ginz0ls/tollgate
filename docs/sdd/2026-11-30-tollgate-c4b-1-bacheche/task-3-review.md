# Task 3 (C4b-1): le regole pure delle bacheche — revisione

Pacchetto: `review-t3-9c6a78a..22eecf7.diff` (un commit, `22eecf7`, 4 file, +448/−3). Revisore: Fable, in sola lettura.

## Aderenza

- ✅ **File del piano.** Creati `bin/tollgate_analysis/boardview.py` e `tests/test_boardview.py`; modificati `bin/tollgate_analysis/outbound.py` e `tests/test_outbound.py`. Nessun altro file toccato.
- ✅ **D11.** `turn.py` non è nel diff; `shown_turn` passa i `WaitItem` non superati a `TurnFacts` (`boardview.py:97`). Controllato su `turn.py` a `22eecf7`: `waiting_on` guarda solo se la lista è vuota.
- ✅ **Costanti alla lettera.** `MAIN_TITLE`, `STATUS_FIELD`, `COLUMNS`, `PHASE_LABELS`, `SIZE_LABELS`, `TURN_LABELS`, `LEVEL_LABELS` (`boardview.py:21-24`, `:61-66`) coincidono con il brief. `project_title` dà `f"{repo} · tollgate"` (decisione 9).
- ✅ **`effective_turn`** dà `agent` per `closed` e il turno dato altrimenti (`boardview.py:85-87`); è l'unico punto della regola.
- ✅ **`shown_turn`** è la formula della decisione 4, una sola: `effective_turn(phase, waiting_on(TurnFacts(phase, non superati)))` (`boardview.py:94-97`). Il test la confronta con il nucleo per ogni fase (`test_boardview.py:67-72`).
- ✅ **`column`** guarda `closed` per primo, poi il turno dell'utente, poi `review`, poi `In corso` (`boardview.py:109-118`). `Da fare` non esce da nessuna fase (`test_boardview.py:35`).
- ✅ **`wait_episode`**: `None` se il turno mostrato non aspetta; il `seq` più alto tra le cose non superate; `phase_seq` solo senza cose. Senza cose `waiting_on` dà `user` solo in `USER_PHASES` (`pr_open`, `approval`), quindi `phase_seq` esce solo in una fase dell'utente. Provato: `wait_episode("blocked", [], 7)` dà `None`.
- ✅ **Colori (decisione 5, C4b S1).** `Da fare` GREEN (`Todo`), `In corso` YELLOW (`In Progress`), `Fatto` PURPLE (`Done`), nuove `In revisione` BLUE e `Aspetta te` RED (`boardview.py:43-49`). Confrontato con la riga S1 di `docs/verifiche/2026-11-30-c4b-sonda.md:29`: coincidono.
- ✅ **Campi (decisioni 6 e 9).** `WORK_FIELDS` ha i dieci campi con i tipi giusti, senza `Status` né `Macchina`; `MAIN_FIELDS` i sei della bacheca principale; `SOFT_FIELDS` i due morbidi (`boardview.py:52-59`).
- ✅ **Etichette chiuse (Review Focus 2).** `ci_label`, `review_label`, `pr_label`, `ratio` e `column` danno solo forme fisse più cifre; nessun valore in ingresso finisce nell'uscita come testo. Provato anche con valori non hashabili: nessuna eccezione.
- ✅ **`minute` e `stamp` con la stessa forma.** `minute` esce da `strftime("%Y-%m-%d %H:%M")` in UTC; `stamp` è regex ASCII con `fullmatch` più `strptime` (`outbound.py:139-146`). Il test passa le uscite di `minute` a `_type_ok("stamp", …)`. Un solo scarto, fuori dai dati reali: vedi Minor 1.
- ✅ **`test_stamp_type` dal controllo del tipo**, non da `KINDS` (carry): `tests/test_outbound.py:319-331`.
- ✅ **Strati.** `boardview` importa `dataclasses`, `datetime`, `types` e `level`, `worksize`, `turn` del suo pacchetto. `test_analysis_isolation` scorre ogni file di `tollgate_analysis`, quindi copre il modulo nuovo.
- ✅ **Nessun nome della parte 2** nel codice: niente avvisi, Telegram, macchina, allineamento. `Macchina` compare solo nel test che ne prova l'assenza, come chiede il brief.
- ✅ **I tredici test del piano ci sono**, più `test_wait_item_is_frozen`.
- ✅ **Commit.** Oggetto `tollgate C4b-1: regole pure delle bacheche`, riga `Co-Authored-By` di opus, nessun `__pycache__`.
- ✅ **Evidenze.** `suite-task-3.log`: 4891 test verdi con 3.11.16 e 3.13.5, `exit 0`, nessun «unclosed». Ho rilanciato solo i file del task su una copia `git archive 22eecf7`: 23 test, verdi.
- ⚠️ **Per il Task 6, non per questo.** La decisione 9 dà a `Task` la forma `<fatti>/<totali>` senza percentuale; `ratio` dà `12/30 (40%)`. Il brief chiede solo `ratio`, quindi qui non manca niente, ma chi scrive `card_values` deve decidere la forma di `Task` e non riusare `ratio` alla cieca.

## Punti di forza

- La regola del turno sta in tre funzioni di una riga, e il test la lega al nucleo invece di ricopiarla.
- `SIZE_LABELS` e `LEVEL_LABELS` nascono da `worksize.LABELS` e `level.LEVELS`: una sola fonte, e il test lo verifica.
- Tutti i dizionari pubblici sono `MappingProxyType`, le dataclass sono `frozen`, e i test provano che non si modificano.
- `test_labels_are_closed_sets` usa valori ostili veri (un percorso, liste, booleani, stringhe quasi giuste).
- `test_stamp_type` copre i casi cattivi che contano: secondi in più, `24:00`, 30 febbraio, cifre a larghezza piena, a capo finale.
- `test_wait_episode` prova il `seq` 0 e il veto superato con `seq` più alto delle cose vive: una regola sbagliata non passerebbe.

## Rilievi

### Critical

Nessuno.

### Important

Nessuno.

### Minor

1. **`minute` non dà sempre la forma di `stamp`** (`boardview.py:139-147`). Con un anno sotto il 1000, `strftime("%Y")` non mette gli zeri: `minute("0999-01-01T00:00:00Z")` dà `999-01-01 00:00`, che `stamp` rifiuta (mentre `stamp` accetta `0999-01-01 00:00`). Con `0001-01-01T00:00:00+02:00` esce `OverflowError`, fuori dai due errori dichiarati nel docstring. Le ore di tollgate non arrivano mai lì, e un valore fuori forma verrebbe comunque fermato da `stamp`, quindi non è un rischio reale. Correzione: comporre la stringa con `f"{m.year:04d}-…"`, oppure dire il limite nel docstring.
2. **`minute` accetta più di «un'ora»** (`boardview.py:144`). `fromisoformat` prende anche una data sola (`2026-11-30` → `2026-11-30 00:00`), la forma compatta e le settimane ISO (`2026-W48-1`). L'uscita resta nella forma giusta, ma una data senza ora diventa mezzanotte in silenzio. Basta una riga nel docstring, o un test che fissi il comportamento.
3. **`pr_label(0, …)` dà `#0 aperta`** (`boardview.py:170`). `_count` ammette lo zero, giusto per `ratio` e per i rilievi, non per il numero di una PR. Correzione: chiedere `number >= 1`, con un caso nel test.
4. **Scelte del report senza test** (`tests/test_boardview.py`). `review_label(("needs_fix", 0))` → `da correggere (0 rilievi)` (`boardview.py:164`) e `column` con fase o turno sconosciuti → `In corso` sono solo nel report, o provate solo per appartenenza a un insieme. Un'asserzione esatta ciascuna le fissa.
5. **`_CI_LABELS` è un `dict` modificabile** (`boardview.py:67`), mentre le altre tabelle sono in sola lettura. È privato: solo coerenza.
6. **In `column` la chiamata a `effective_turn` non cambia niente** (`boardview.py:114`): a quel punto `phase` non è mai `closed`. Si può lasciare, perché tiene la regola in un punto solo come vuole la decisione 4.

## Valutazione

**Qualità del task:** Approvato

**Motivo:** Il codice rispetta il brief, le decisioni 4, 5, 6 e 9 e D11 alla lettera; le etichette sono insiemi chiusi e i test lo provano con valori ostili. Restano sei minori, nessuno tocca un dato reale; il primo e il terzo valgono una correzione veloce al prossimo giro.
