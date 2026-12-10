# Task 16: revisione (spec rev 40, progetto di C, piano principale)

Commit `097fc06`, BASE `0877119`. Revisore in sola lettura. Solo documenti: tre file, 75 righe aggiunte, 29 tolte.

Come ho lavorato: ho letto il pacchetto una volta, con un diff a parole fatto dal pacchetto stesso (le righe sono lunghissime). Ogni frase nuova o cambiata l'ho confrontata con il sorgente di una copia `git archive 097fc06` in `/tmp/tollgate-rev-…`, cancellata alla fine. Una sola prova eseguita, mirata (vedi I1), con stato e `HOME` temporanei. Nessun `gh`, nessuna rete, nessun file segreto aperto, suite non rilanciata.

## Aderenza: ✅ (con un rilievo Important di verità, I1)

Requisiti del brief:

- ✅ Step 1, spec rev 40. Sezioni 1.2, 3, 3.1, 3.2, 7.1, 7.2, 7.4, 11.3, 12.2, 16, 18.4, 20 toccate; decisioni 20-31 riportate nella riga 40 dello storico (`:2473`).
- ✅ Step 2, progetto di C. Note datate «a C4b-2 costruita» in 4.3 (`:113`) e in 8 (`:181`, `:183`). Le scelte «utente» non sono cambiate: il diff aggiunge solo note e corregge due frasi (`:98`, `:112`).
- ✅ Step 3, piano principale. Stato (`:8`), riga C4b (`:31`), sezione 3 (`:52`), sezione 8 (`:200`, `:228-235`). Nella riga che comincia con `| **C4b` c'è «C4b-1 unita su» (1 volta) e non c'è «C4b-2 unita su» (0 in tutto il file, 0 nelle due spec).
- ✅ Step 4. `suite-task-16.log`: 5136 test, `OK` su Python 3.11.16 e 3.13.5, `exit 0`, nessun avviso nel log.
- ⚠️ Step 4, non verificabile: il log non dice se la corsa era quella con `PYTHONWARNINGS=error::ResourceWarning` o quella semplice; il brief le chiede tutte e due. Per un commit di soli documenti il rischio è nullo e le tre corse finali la rifanno.
- ✅ Step 5. Oggetto del commit giusto, `Co-Authored-By` del modello, riga `Claude-Session` ammessa dalla ruling.

Decisioni del controller (tutte presenti, verificate sul codice):

| Decisione | Dove | Codice |
|---|---|---|
| D1, regola del veto | spec `:1689`, progetto `:113` | `boards.py:62` `LEAD_EVENTS`, `:268-288` `_effect_veto`, `runner.py:227-240` `_lead_seen` ✅ |
| Risposta in chat NON chiude (ruling rovesciata) | spec `:1689`, `:2473`; progetto `:113` | `hooks/run:20-25` ✅. Nessuna frase contraria rimasta (cercato «session_seen», «risponde in chat», «primo hook di»: restano solo nella frase storica «Fino alla rev 39») |
| D1 bis, i due costi del veto | spec `:1689` | ✅ |
| Due letture all'inizio di un'attesa | spec `:1696` | `ghops.py:831-839` (`prepare`) e `:849-851` (`run`) ✅ |
| Notificatore N1-N7, K1, lucchetto, timbro, uscita, variabile dei tempi | spec `:1697-1708`, `:275` | `ghdrain.py:58-68`, `:528-813`; `boards.py:679-699` ✅ |
| Uscita `errors`, `sent`, memoria (`id`, `rev`), costi N1 e N2 accanto a 23 e 29 | spec `:1703`, `:1704`, `:1708` | `ghdrain.py:494-506`, `:539`, `:573-579`, `:606-613`, `:652-655` ✅ |
| Cessione anche senza rivendicazione; resta dopo la chiusura; decisione 26 corretta così | spec `:1709`, `:1710`; progetto `:181` | `ghops.py:816-818`, `boards.py:483-500` ✅ |
| `apply_align` toglie `status_moved` se la colonna è cambiata | spec `:1710` | `boards.py:588-614` ✅ |
| `board align` rilegge `BoardItems` per ogni lavoro; `notify` di `board align` parte al primo hook | spec `:268`, `:1707`, `:1710` | `ghops.py:664-667`, `:805`; `board_cli.py:411-481` (nessun `kick_notifier`) ✅ |
| Minori di testo della parte 1 (spec `:1681`, progetto `:112` e `:98`, storico riga 39) | spec `:1689`, `:2472`; progetto `:98`, `:112` | ✅ |
| Minori 32 e 41 | spec e docstring già giusti (`boards.py:136`); resta la riga del piano di C4b, fuori dai tre file | ✅ con scostamento 1 |

Repo pubblico: nelle righe aggiunte nessun nome utente, host, login, chat id, token o chiave (cercate forme di token, di chiave, numeri di 6 o più cifre, percorsi personali: 0).

Coerenza tra i documenti: spec, progetto di C, piano principale e `docs/uso/bacheche.md` dicono la stessa cosa su risposta in chat (`bacheche.md:147`, `:201`), cessione (`:264`, `:266`), 30 minuti e avviso doppio (`:195-199`), `retry` senza `--id` (`:432`), `--json` senza le righe nuove (`:410`). I fatti di Telegram della sezione 16 sono quelli di `fatti-verificati.md:62-65` e `:71`, con parole proprie.

### Gli scostamenti del report

1. Minore 32 fuori dai tre file: **accettato**. La riga è nel piano di C4b, che il brief non dà al task; il ledger lo ha già come P1 rinviato.
2. Riga 40 nello storico: **accettato**, è dovuta.
3. Nomi degli strumenti delle letture: **accettato e verificato**. `hooks/run:62-73` (PostToolUse di `Read`, `Grep`, `WebFetch`, `WebSearch`, `mcp__*` senza `agent_id` esce) e `:81-101` (PreToolUse di `Read` e `Grep`); `WebFetch` e `WebSearch` non hanno PreToolUse in `hooks/hooks.json`. Vedi M2 per ciò che manca.
4. «Una domanda» che chiude l'attesa del veto e ne apre una sua: **accettato**, è più vero della pagina (minore N2 del Task 15).
5. Costo O1 scritto come aperto, senza rimedio non verificato: **accettato**.
6. Chiavi `meta` della rev 39 aggiunte alla tabella: **accettato**, esistono tutte (`boards.py:45-48`).
7. I tre minori di testo presi da W: **accettato**.

### I dubbi del report

- **«finish, sync» contro `LEAD_EVENTS`: ha ragione l'implementatore.** La ruling nomina i comandi; gli eventi che nascono solo da quei comandi sono `finish_check` (`finishcheck.py:174`) e `base_realigned` (`phases.py:158`), e il commento di `boards.py:58-61` lo dice. L'evento `sync` della coda non supera il veto. La spec con i nomi del codice è giusta.
- **`board status` che scrive l'id della macchina: la frase della spec è falsa a metà.** Vedi I1.
- **Altri hook del coordinatore che chiudono l'attesa: la regola generale scritta è vera**, ma i casi che sorprendono non sono nominati. Vedi M2.

## Punti di forza

- La sezione «Le cose in attesa» è riscritta bene: regola, chi scrive `board_lead_seen:`, perché la risposta in chat non conta (con il motivo nel wrapper e il test), la regola vecchia tenuta come storia in una frase sola, i costi di D1 bis con i nomi veri degli eventi.
- Il notificatore è descritto regola per regola e ogni numero torna con il codice: 120/5/600/3600 s, 5 prove ogni 0,2 s, 5 s di K1, 5 passi falliti, 1800 s, 1 MB, 10 s. L'ordine dei controlli di K1 nella spec è quello di `kick_notifier`.
- I costi sono scritti come costi, anche quelli scomodi: cessione a sé stessi, voce `board_reported` che resta, avviso in più per riavvio, avviso perso, O1 aperto.
- Le stringhe stampate citate in 3.1 (`board align`, `board telegram …`, `board status`) corrispondono lettera per lettera a `board_cli.py`.
- La sezione 16 separa i fatti dai non fatti e non promette che `/token` revochi la chiave vecchia.
- Il blocco nuovo del piano principale (`:228-235`) riporta i minori rinviati dei Task 9-15 come sono nel ledger.

## Rilievi

### Critical

Nessuno.

### Important

**I1. `docs/superpowers/specs/2026-10-08-tollgate-nucleo-design.md:267`: «(`boards.machine_id`, che lo sceglie se manca, anche con `--json`)» è falso.**
- Cosa: in `bin/tollgate_core/board_cli.py:566-572` `boards.machine_id(conn)` sta dentro `if not as_json:`. Con `--json` l'id non si sceglie e non si scrive.
- Prova mirata (su una copia, stato e `HOME` temporanei): dopo `board status --json` in `meta` ci sono 0 righe `board_machine`; dopo `board status` senza opzioni, 1.
- Perché conta: è il metro del task (ogni frase dice il vero sul codice) ed è proprio il punto che il report segnala come dubbio, con l'affermazione sbagliata («`machine_id` è chiamato anche con `--json`»). Chi legge la spec crede che un comando usato dagli script scriva nel DB.
- Come correggere: «(`boards.machine_id`, che lo sceglie e lo salva in `meta` se manca; con `--json` non lo chiama)». La parte vera resta: `board status` senza `--json` scrive nel DB la prima volta.

### Minor

**M1. spec `:1698`: «comando nascosto `board notify-wait`».** Non è nascosto: `bin/tollgate_core/cli.py:117-118` gli dà una riga d'aiuto in `board --help`; soppresso è solo `--stamp` (`:119`). Scrivere «comando di servizio» o «che avvia solo K1».

**M2. spec `:1689` (e `:294`): gli hook del coordinatore che chiudono l'attesa senza il sì dell'utente non sono nominati.** La regola generale è vera, ma tre casi sorprendono e una frase li direbbe:
- un `UserPromptSubmit` con `<task-notification>` (un subagente in background che finisce) arriva a Python senza `agent_id` (`hooks/run:20-24`) e scrive `board_lead_seen:`;
- un `SessionStart` della stessa sessione (`resume`, `compact`) e un `UserPromptExpansion` (l'utente che lancia un comando con la barra): quindi «una risposta solo in chat non chiude l'attesa» vale per il testo, non per un comando con la barra;
- il PreToolUse di uno strumento `mcp__*` del coordinatore arriva a Python (matcher di `hooks/hooks.json`), mentre il suo PostToolUse no.
Dall'altro lato, «solo quelle letture» non è l'elenco completo: gli strumenti senza hook (`Glob`, la lista delle cose da fare…) non chiudono l'attesa nemmeno loro.
Nota per la revisione finale, fuori da questo task: il primo caso (la fine di un subagente in background chiude un'attesa che aspetta ancora il sì) è comportamento del codice e va contro lo spirito di D1; da decidere lì se è un costo da scrivere o da correggere.

**M3. spec `:1689`: «o un `session_start`».** La ruling D1 bis dice «un suo `session_start` legato al lavoro», e `_effect_veto` guarda solo gli eventi con `work = ?` (`boards.py:281-283`). Scrivere «o un `session_start` legato al lavoro».

**M4. progetto di C `:113`: «un hook di un subagente, o il suo ritorno, non la chiude più» contro, tre frasi dopo, «l'attesa dura fino a un hook del coordinatore, di norma alla fine del subagente».** Tutte e due vere solo se «ritorno» vuol dire `SubagentStop`: quello non chiude, ma il PostToolUse di `Agent` del coordinatore, subito dopo, sì. Scrivere «né il suo `SubagentStop`». Nella stessa nota «il wrapper degli hook esce prima di Python a ogni prompt dell'utente» è più largo del vero (non con `<task-notification>`); la spec lo dice giusto.

**M5. spec `:122` (1.2): «il rimedio è revocarla con @BotFather (16)».** La sezione 16 (`:2278`) mette tra i non fatti proprio che la revoca renda inutile la chiave vecchia; 11.3 e la pagina dicono prima «un bot nuovo». Allineare: «creare un bot nuovo, o revocare la chiave, con @BotFather».

**M6. spec `:237`: l'elenco degli import di `telegram`** («`boardtoken`, `ghops`, `paths`, `boardview` e `outbound`») salta `ghcli` (`telegram.py:29`, `from .ghcli import Secret`). Stesso strato, nessun effetto sulla regola.

## Valutazione

**Aderenza ai requisiti:** ✅ (tutte le decisioni del controller presenti e verificate; un ⚠️ sulla forma della corsa della suite).

**Qualità del task:** Da correggere.

**Motivo:** una frase della spec dice il falso sul codice (I1, tre parole da cambiare), nel punto che il report stesso segnalava. Il resto delle 75 righe regge il confronto con `bin/` a `097fc06`; i sei minori sono precisazioni di testo.
