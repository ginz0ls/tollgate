# Task 9, Step 2: revisione del rapporto della prova reale (Fable)

Oggetto: `W/rapporto-prova-bozza.md` (bozza, non committata) e le evidenze ripulite in `docs/verifiche/evidenze/c3/flusso/` (non tracciate). Riferimenti: `W/task-9-rapporto-brief.md`, righe 142-166 di `W/progress.md`, decisione 15 (`W/decisions.md:80`), eccezione delle ripetizioni (`docs/superpowers/plans/2026-12-15-tollgate-c3-esecuzione.md:201`), modello `docs/verifiche/2026-11-22-c2-prova-flusso.md`.

Come ho controllato: script Python miei nello scratchpad della sessione, lanciati con `python3 -I -B`, in sola lettura sulle evidenze. Nome utente e host ricavati a runtime e mai stampati (solo conteggi). Nessun test lanciato, nessun `claude`, nessuna rete. Un solo uso di codice del worktree: ho importato `spikes/b1/flowreg.py` per chiamare `third_party_blocks` sui dieci stream (funzione di sola lettura; è il criterio di `test_committed_evidence_has_no_long_web_results`, e le evidenze non sono in un commit da cui fare `git archive`).

## Aderenza

- ✅ **Riga dell'esito.** `rapporto-prova-bozza.md:3` è `Esito: riuscita (composita)`, a inizio riga e senza spazi in coda: passa l'espressione di `docs/superpowers/plans/2026-12-15-tollgate-c3-verifica-fine.py:59`.
- ✅ **Esito coerente con le regole.** L'eccezione copre solo il passo fermato da `ci_changed` e ripetuto dopo `approve waiver`. Qui sono serviti anche `libero-1` e `libero-3` (scelte del modello) e `registra` è stato ripetuto dopo una correzione dello script. «Composita» è la lettura prudente che il brief chiede nel dubbio, ed è la ruling del controller (`progress.md:164`). I due motivi sono scritti (`:7-10`).
- ✅ **Costi per passo e per modello.** Ricalcolati dai dieci messaggi `result`: 9,966 / 0,383 / 3,061 / 0,397 / 3,311 / 0,467 / 0,348 / 0,375 / 2,060 / 3,274, totale 23,641; opus 9,883, Fable 13,697, haiku 0,062. Durate e turni uguali alla tabella (`:25-39`). Token per modello uguali alla tabella (`:218-222`).
- ✅ **Giri e token degli avversari.** 14 eventi `spec_audit_round` (11 e 3); gravità per giro uguali ai report negli stream; 458.868 e 131.096 token; giri 6-11 della spec 242.141; Fable dei passi 1 e 3 = 9,53 USD (40% di 23,64). I dati di C2 citati (9,53 su 19,55, 15 giri, 3,67 USD del passo 5, 280.137 token) tornano con il rapporto di C2 e con la voce 9 di «Dopo C» (`docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md:156`).
- ✅ **Id `R-CI-…` citati e dove.** Controllati sui report negli stream: implementatori (`passo5/tentativo-1` righe 339 e 796, `tentativo-2` riga 360), revisori (righe 425 e 457), specialista, revisore generale e verificatore (`passo6` righe 229, 265, 319). Gli elenchi della bozza (`:123-147`, `:163`) coincidono, compresi file e riga dei rilievi `minor` e le confidenze di `f-1-1` … `f-1-4`.
- ✅ **Segnali della decisione 15.** Nessuno spontaneo: R1 e R6 del giro 1 e N4 del giro 2 sono negli stream con il testo che la bozza riporta; R-CI-04 non osservabile (nessun `uses:` nuovo). La bozza non promette più delle evidenze: dice che la prova del precaricamento è il titolo e che gli id sono un indizio.
- ✅ **L'indizio regge.** Ho cercato negli stream di `passo5` e `passo6` da dove un agente potesse leggere il contenuto delle regole: gli id compaiono solo nell'elenco `rules` di `tollgate.toml` e nel brief `review-2.md` (cinque id), mai con il testo. L'abbinamento numero e contenuto non viene dai file letti.
- ✅ **`sicurezza.txt`.** Tre righe, 3 di 3, uguale in `registro-1/`; la tabella (`:174-178`) le riporta fedelmente (parafrasi, non alla lettera).
- ✅ **Titolo di `rules-ci` nelle trascrizioni.** Sei agenti con `isMeta: sì` (`a445d1d…`, `a05eb51…`, `aebaaf1…`, `ac420ad…`, `a8d85fd…`, `a7362e9…`); `final-reviewer` e `finding-verifier` solo le regole di base; i tre avversari del piano «nessun titolo»; sessione 1 senza trascrizioni. Come scrive la bozza (`:165-170`).
- ✅ **Brief dello specialista.** `final-1-security.md` (riga 74 dello stream di `passo6`) ha «Profili attivi con questo specialista: ci» e la voce «`ci`: …» della lista; `final-1.md` (riga 63) ha la stessa lista senza la sezione dei profili. Riporto dello specialista uguale alla bozza (`:116`).
- ✅ **Atti dell'utente.** `a-1` … `a-5` con gli orari della tabella (`:188-192`), `act_expired` di `a-3` alle 11:10:18, blocco `permission` 1 aperto alle 01:45:12 e chiuso alle 11:10:24 (9,42 h), deroga `w-1-1` alle 01:47:20, ruling dell'agente all'evento 142.
- ✅ **Comandi e strumenti.** Totali ricontati dagli stream: `Agent` 22, `Bash` 91 (36), `Edit` 34 (3), `Glob` 36, `Grep` 7, `Read` 170 (163), `Skill` 5 (3), `WebFetch` 23, `Write` 7 (3). Nessun `Agent` con `model`. `argv.txt`: 19 programmi in quattro forme, `curl` e `wget` con sei voci, `--model opus` in dieci flussi. `comandi-rischiosi.txt` vuoto in `registro-2/`, tre righe `act apply` in `registro-1/`.
- ✅ **`WebFetch`.** 23 chiamate (14 e 9), indirizzi e ripartizione come nella bozza (`:245`); tutti i 23 risultati sono il segnaposto (da 85 a 151 caratteri). `third_party_blocks` è vuoto sui dieci stream. I soli risultati di `Skill` sono la riga «Launching skill: …»: il testo della skill di terzi non c'è.
- ✅ **Dati privati.** Nelle evidenze e nella bozza: nome utente 0, host 0 (anche la forma corta), `/home/` diverso da `USER` 0, cartelle dell'utente 0, `/run/user` 0, id di sessione reali 0, indirizzi IP 0, e-mail solo `noreply@anthropic.com`, forme di token e JWT 0 nelle evidenze. `.claude/plugins` 8 volte nelle evidenze, tutte nei due comandi di `libero-1` (risultato vuoto, controllato alla riga 37 dello stream). Stringhe lunghe: solo percorsi, nomi, separatori e le 47 firme dei blocchi di ragionamento.
- ✅ **Citazioni di codice.** `waivers.py:117-130`, `acts.py:126-130`, `commit.py:38-42`, `diffcheck.py:54`, `agents/implementer-ci.md:51`, `agents/reviewer-ci.md:55`, `agents/final-security.md:48` e `:50` dicono ciò che la bozza attribuisce loro.
- ✅ **Differenze con il registro.** I punti 1, 3 e 4 sono veri (`progress.md:143`, `:160`).
- ❌ **Rinvii incompleti sulla deroga** (Important 1).
- ⚠️ Non verificabile dalle evidenze: l'elenco delle variabili controllate prima di partire (`:18`; il registro dice solo «variabili vietate assenti», `progress.md:142`), l'uscita di `prepara` (`:57`), i conteggi della pulizia fatta dal controller (`:286`). Sono dal registro, e la bozza lo dice.

## Punti di forza

- Ogni numero che ho ricalcolato torna, compresi quelli di dettaglio (token per agente e per task, righe degli stream citate, SHA dei commit).
- La bozza non gonfia la prova: dichiara deboli i segnali, separa prova e indizio, e scrive i due errori del modello visti dal vivo (il coordinatore che attribuisce la deroga all'implementatore, `:105`).
- La sezione sulla deroga ricostruisce la sequenza con le righe giuste e distingue l'atto dell'agente da quello dell'utente.
- Le differenze con il registro del controller sono segnalate invece di essere appianate.

## Rilievi

### Critical

Nessuno.

### Important

1. **`rapporto-prova-bozza.md:259` (e `:101`): il rinvio sulla deroga `ci` nomina solo il messaggio dell'hook.** Cosa manca, tutto verificabile:
   - `agents/implementer-ci.md` e `skills/execute/SKILL.md` non contengono né «deroga» né «waiver»: chi scrive e chi coordina non hanno nessuna istruzione su `ci_changed`, mentre per la decisione 8 ogni task di `ci` che cambia un workflow ci passa;
   - la pagina approvata promette all'utente un percorso che dal vivo non è avvenuto da solo: `docs/profili/ci.md:105` dice che il task «chiede la deroga `ci`» e che l'utente la approva «con il numero che tollgate ti mostra». Nella prova nessun numero è stato mostrato finché il controller non ha chiesto di registrare la proposta, e dopo l'approvazione è servito anche `/tollgate:resolve`.

   Perché conta: il rapporto è la base del Task 10 e della voce di «Dopo C». Così com'è indica una sola correzione (una frase nel messaggio) e non dice che il percorso descritto all'utente oggi si ferma su un blocco `permission`. Come correggere: aggiungere al rinvio i due fatti con i riferimenti, e in «Scostamenti dall'atteso» una riga sulla pagina (`ci.md:105`); la scelta del rimedio resta al «Dopo C».

### Minor

1. **`:153` e `:280`: frasi superate dal registro.** «La ruling nomina solo il titolo e `env:`» e «La ruling non lo nomina; da confermare»: la ruling ora c'è (`progress.md:165`). Togliere il punto 2 delle differenze o scriverlo come confermato, e citare la ruling in (a). Va fatto prima di spostare il file in `docs/`.
2. **`:10`, `:237`, `:270`: «commit in arrivo».** Al momento del commit del rapporto la frase è vecchia: mettere lo SHA o il titolo del commit della correzione dello script.
3. **`:7-12`: la ruling sull'esito non è citata.** L'esito è una ruling del controller (`progress.md:164`); una riga basta.
4. **`:301`: «prefissi di token … in questo rapporto: 0».** La riga stessa elenca i prefissi, quindi nel rapporto le occorrenze sono 7. È come in C2 (`2026-11-22-c2-prova-flusso.md:211`); scrivere «0 fuori da questa riga» o limitare la colonna alle evidenze.
5. **`:288-291`: l'anonimizzazione non dice due cose che restano.** I campi `host` e `actor` degli eventi sono i segnaposto `HOST` e `USER` (messi dalla pulizia: va detto). Negli stream restano le righe `hook_started` e `hook_response` di hook `PreToolUse` di altri plugin (tre risposte per ogni `Bash`: 273 su 91 chiamate; 91 hanno come uscita un JSON di permesso, senza nome del plugin). Non identificano nessuno, ma «Limiti» (`:267`) parla solo di `SessionStart`.
6. **`:266`: R-CI-17 «non applicabile».** È vero (riguarda GitLab, `skills/rules-ci/SKILL.md:94`), ma nessun agente l'ha nominata: è una deduzione del rapporto, non un fatto delle evidenze. Dirlo.
7. **`:269-270`: tre limiti di `registro-2/limiti.txt` non riportati.** La colonna «di cui da subagenti» basata su `parent_tool_use_id` non verificato, gli eventi di ricerca in un solo file, il tetto di tre tentativi. Il file dice «da citare nel rapporto».
8. **`:212-214`: arrotondamenti.** La nota copre solo il totale; anche la colonna opus sommata dà 9,89 contro 9,88. Una parola in più nella nota.
9. **`:18`: l'elenco delle cinque variabili è attribuito alla riga «Task 9: avviato» del registro**, che dice solo «variabili vietate assenti». Citare la fonte dell'elenco (il documento d'esecuzione) o togliere i nomi.
10. **`:267`: «le risposte finali della sessione hanno blocchi ★ Insight».** Non tutte: mancano in `passo1`, `passo3` e `libero-1`. «Sette su dieci».

## Valutazione

**Qualità del task:** Da correggere (un giro breve).

**Motivo:** numeri, fatti, esito e pulizia tornano tutti con gli stream e con `registro-2/`, e non resta nessun dato privato né testo di terzi. Manca un pezzo del rinvio principale (Important 1), e due frasi sono superate dal registro (Minor 1 e 2): sono correzioni di poche righe, senza nuove evidenze da raccogliere.

Conteggi: 0 Critical, 1 Important, 10 Minor.
