# Ri-revisione del giro di correzione 1 del Task 7 (C4b-1)

Diff rivisto: `review-t7-fix1-8036619..bb7592f.diff` (commit `bb7592f`). Ri-revisore: Fable, in sola lettura.
Il codice di riferimento l'ho letto da HEAD `bb7592f` (worktree pulito). Nessun test lanciato: nessun dubbio preciso lo chiedeva. I log del report ci sono e dicono ciò che il report afferma (`task-7-fix-1-red.log`: `failures=6`; `task-7-fix-1-green.log`: `Ran 10 tests … OK`; `suite-task-7-fix-1.log`: `Ran 4981 tests … OK`, `exit 0`).

### Verdetti sui rilievi

**I1. La ricetta per tenere spento un repo promette più del vero con un lavoro già aperto.** INDIRIZZATO.
- `docs/uso/bacheche.md:177`: «Se in quel repo c'è un lavoro già aperto, la riga non basta: quel lavoro legge la configurazione dalla sua base […] e i suoi hook aggiornano tutto il repo (anche la scheda del repo e le schede degli altri lavori). Per tenerlo spento del tutto, chiudi prima quei lavori, oppure togli il token con `board token remove` finché non sono chiusi.» Vero sul codice: `runner.py:292-294` (configurazione dalla base del lavoro), `boards.refresh` (tutti i lavori aperti del repo più `_repo_card`; esce subito senza token).
- `docs/uso/comandi.md:219`: «unito sul ramo predefinito di un repo e inviato a GitHub, solo per i lavori che partono dopo (un lavoro già aperto legge la configurazione dalla sua base)».
- `tests/test_docs.py`: «la riga non basta» e «chiudi prima quei lavori» cercate nella pagina, «solo per i lavori che partono dopo» in `comandi.md`.

**M1. Valori letti da GitHub fermi senza attività locale.** INDIRIZZATO. `bacheche.md:78`: la scheda del repo parte solo dopo un'attività locale e al più ogni 10 minuti; CI rossa o issue chiusa dal sito si vedono alla prossima partenza. Codice: `boards.refresh` (esce se `seen["seq"] == seq`), `_repo_card` (`REPO_CARD_MIN_S`). Parola nel test.

**M2. «Alla fine di ogni hook».** INDIRIZZATO. `bacheche.md:122`: «degli hook che seguono un'azione […] (e di quelli che aprono una domanda o fermano un comando con effetti) […] e con tollgate acceso». Codice: `runner.py:378` (`not control or (denial and rule == "effects") or executed`), `CONTROL_EVENTS` senza la domanda all'utente, `_off_active` all'inizio di `run_hook`.

**M3. «La coda» non allineata.** INDIRIZZATO. `bacheche.md:210`: «subito, senza aspettare i 30 secondi, quando cambia una colonna di una scheda o la `Fase` della scheda del repo». Codice: `runner.py:409-410` (`urgent` con `progress.signals > 0`), segnali in `boards._card` (`Status`) e `_repo_card` (`new_phase`).

**M4. `board-errors.log`.** INDIRIZZATO. `bacheche.md:307`: «e del giro che alla fine degli hook calcola le schede». Codice: `runner.py:386-388`.

**M5. Titolo in minuscolo.** INDIRIZZATO. `bacheche.md:65`: nome del repo sempre in minuscolo, `Mio-Sito · tollgate` non adottato. Codice: `boards._project_title` (slug del `repo_key`), `ghops.find_project` (`node.get("title") != title`, confronto esatto). Parola nel test.

**M6. `Fase` della scheda del repo.** INDIRIZZATO. `bacheche.md:73`: «Come `Ultima attività`, si scrive solo se l'attività di questo computer non è più vecchia di quella sulla scheda.» Codice: `ghops.update_repo_card:756-757` (`_stamp(last) >= seen`).

**M7. Descrizioni delle cinque colonne.** INDIRIZZATO. `bacheche.md:116`: «Delle sue cinque riscrive le loro descrizioni: una descrizione che hai cambiato a mano si perde alla riparazione.» Codice: `ghops._wanted_columns` (`description: column.description`, colore tenuto). Parola nel test.

**M8. «o tu non rispondi».** INDIRIZZATO. `bacheche.md:146`: «finché l'agente non fa altro o tu non approvi»; la frase dopo non la contraddice più.

**M9. `approve size`.** INDIRIZZATO. `bacheche.md:82`: «(se cambi tu la taglia, con `approve size`)».

**M10. Test.** INDIRIZZATO. `tests/test_docs.py`: `vista «Board»` al posto di `Board`; le righe dei rifiuti e dei doppioni vengono da `board_cli._rejected_line` e `board_cli._duplicate_lines` (il conto sostituito con `<n>`) e si cercano tra apici inversi nella pagina. Ho rifatto a mano la sostituzione: le tre righe prodotte coincidono con `bacheche.md:153`, `:154` e `:167` (e con `:265-268`). La riga dei repo di altri resta scritta a mano perché nel codice non ha una funzione sua: il report lo dice, ed è accettabile.

**Riallineamento al giro del Task 6.** INDIRIZZATO.
- «ultima scritta» (`bacheche.md:261`) e `last_done_at` (`gestionale.md:56`): le voci chiuse senza invio per un repo di altri non contano. Codice: `ghqueue.summary` (`result IS NOT FOREIGN_RESULT`).
- Riga dei Project «tollgate» doppi: nella pagina è una riga sola (`:153`, `:267`), come `board_cli._duplicate_lines` (una volta, conto più alto); ora il test la prende dal codice.
- In più, i rifiuti (`bacheche.md:163`): si riprova quando cambia la parte rifiutata o nome utente, macchina, cartella personale. Codice: `boards._fingerprint` (soli campi rifiutati più `machine = (home, host, user)`).

### Danni nuovi nel diff della correzione

Nessuno.

Due note sotto la soglia di Minor, che non chiedono un giro:
- `bacheche.md:78`: «al più ogni 10 minuti se non cambia la `Fase`». La scheda del repo parte subito anche alla chiusura di un lavoro che non cambia la `Fase` (`_repo_card`, `closing`). La pagina dice quindi una frequenza un po' più bassa del vero: nessun danno per chi legge.
- `bacheche.md:122`: tra gli hook che fanno partire il giro manca quello che esegue un effetto approvato (`executed`). Semplificazione, come quella già accettata in M2.
- Test (M10): la forma al singolare («1 scritta rifiutata dal filtro») resta controllata solo a mano; la sostituzione di `2 ` con `<n> ` regge finché i messaggi non contengono altri «: 2 ».

### Osservazioni fuori ambito

Nessuna.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
