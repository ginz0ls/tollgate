# Task 9, Step 2: ri-revisione del giro 1 del rapporto (Fable)

Oggetto: `W/rapporto-prova-bozza.md` dopo il giro 1 (310 righe, non versionata: nessun diff, ho riletto le parti cambiate). Rilievi di partenza: `W/task-9-review.md` (1 Important, 10 Minor). Sola lettura, script miei con `python3 -I -B`, nessun test.

## Verdetti sui rilievi

**I1. Il rinvio sulla deroga `ci` nominava solo il messaggio dell'hook.** INDIRIZZATO. `rapporto-prova-bozza.md:262` ora dice che né `agents/implementer-ci.md` né `skills/execute/SKILL.md` nominano «deroga» o «waiver» e che `docs/profili/ci.md:105` promette un numero che dal vivo non è comparso; `:254` aggiunge lo scostamento sulla pagina, con `libero-1` e `/tollgate:resolve`. Il rimedio resta al «Dopo C», come chiesto.

**M1. Frasi superate dal registro sul permesso in scrittura.** INDIRIZZATO. `:155` cita la ruling del controller; il punto 2 delle differenze è stato tolto e la sezione dice «tre punti» (`:280-284`). Nessun rimando rimasto a «vedi Differenze» né «da confermare».

**M2. «Commit in arrivo».** INDIRIZZATO. `:10`, `:239`, `:273` hanno `SHA-GREP` (segnaposto voluto) e il titolo del commit; «in arrivo» non compare più.

**M3. La ruling sull'esito non citata.** INDIRIZZATO. `:12`.

**M4. «Prefissi di token in questo rapporto: 0».** INDIRIZZATO. `:305`: «0 fuori da questa riga».

**M5. Anonimizzazione: `HOST`, `USER` e hook di altri plugin.** INDIRIZZATO. `:294` (167 `host` e 5 `actor`, ricontati: tornano) e `:270` (righe `hook_started` e `hook_response` di `PreToolUse` e `PostToolUse` di altri plugin).

**M6. R-CI-17 «non applicabile» come deduzione.** INDIRIZZATO. `:269`.

**M7. Tre limiti di `limiti.txt` non riportati.** INDIRIZZATO. `:274`, fedele al file.

**M8. Arrotondamenti.** INDIRIZZATO. `:216`.

**M9. Fonte dell'elenco delle variabili.** INDIRIZZATO. `:20` cita `docs/superpowers/plans/2026-12-15-tollgate-c3-esecuzione.md:199` (controllata: l'elenco è quello) e dice che le evidenze non le nominano una per una.

**M10. «★ Insight» non in tutte le risposte.** INDIRIZZATO. `:270`: sette su dieci, con le tre eccezioni.

## Danni nuovi nelle parti cambiate

Nessuno Critical né Important.

- Minor, `:294`: «In `events.jsonl` ogni `host` è `HOST`»: vale anche per `eventi-c1.jsonl` (26), `eventi-ricerca.jsonl` (4) e `snapshot.json` (1). La frase è vera ma stretta; basta «nei file degli eventi e in `snapshot.json`».

Ricontrollati dopo il giro: riga `Esito: riuscita (composita)` ancora unica e a inizio riga (`:3`); nella bozza nome utente, host, cartelle dell'utente, id di sessione reali e forme di JWT restano a 0.

## Osservazioni fuori ambito

- `SHA-GREP` va sostituito in tre punti (`:10`, `:239`, `:273`) prima del commit del rapporto: un `grep -c SHA-GREP` a 0 è il controllo.

## Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
