---
name: setup
description: Propone la modifica di statusLine.command per avvolgere la statusline con statusline/ctx, che alimenta la guardia del contesto di tollgate, e le regole permissions.allow per WebFetch (per dominio) e WebSearch. Solo l'utente.
disable-model-invocation: true
---

**Programma:** `python3 "${CLAUDE_PLUGIN_ROOT}/bin/tollgate"`: l'interprete seguito dal percorso, sempre tra virgolette (il percorso può contenere spazi; senza `python3` davanti Claude Code rifiuta in un worktree un percorso con spazi). Se la variabile non risulta espansa nel testo, usa il comando `python3 <percorso>` della riga `tollgate: programma` del contesto. Se risponde «tollgate richiede Python >= 3.11», riprova con `python3.11` al posto di `python3`. Per `<radice>` ricava la radice del plugin da quel percorso (la cartella che contiene `bin/`).

`statusline/ctx` è un involucro: legge l'input JSON della statusline, scrive la percentuale di contesto usata per sessione e poi esegue il comando di statusline che gli passi, con lo stesso input. La guardia del contesto di tollgate (avviso e stop) ne dipende.

1. Leggi `~/.claude/settings.json` e non modificare il file: è protetto e la modifica la fa l'utente.
2. Guarda `statusLine.command`:
   - se esiste già un comando, proponi `"statusLine": {"type": "command", "command": "\"<radice>/statusline/ctx\" '<comando attuale>'"}`, con il comando attuale come **una stringa tra apici singoli**;
   - se non esiste una statusline, proponi `"command": "\"<radice>/statusline/ctx\" \"<radice>/statusline/statusline.sh\""`.
   La radice va **sempre tra virgolette**: il percorso può contenere spazi. Se il comando attuale contiene apici singoli, avvisa l'utente di doverli proteggere.
   La radice nella cache del plugin contiene la versione: la riga va riaggiornata a ogni aggiornamento del plugin.
3. Mostra la riga da incollare, indica dove va (`~/.claude/settings.json`, chiave `statusLine`) e di' che la modifica è sua. Se `statusLine.command` ha già `statusline/ctx`, di' che non serve fare nulla.

4. **Permessi per leggere la documentazione.** Gli implementatori aprono pagine pubbliche con `WebFetch` e cercano con `WebSearch`. Senza una regola Claude Code chiede un permesso la prima volta che si apre un dominio nuovo, e il lavoro si ferma su quella domanda. Proponi per prime le regole per dominio, una per ogni sito di documentazione che il progetto usa davvero, da mettere in `permissions.allow` del `.claude/settings.json` del progetto (per esempio `"WebFetch(domain:docs.python.org)"`): valgono solo per quel progetto, non costano niente e il lavoro non si ferma per quei siti. Poi di' in una frase il rischio di un `WebFetch` libero: un `WebFetch` libero può portare dati fuori nell'URL, una pagina scaricata può contenere istruzioni ostili, e tollgate non controlla `WebFetch`. Le voci senza dominio, `"WebFetch"` e `"WebSearch"`, in `~/.claude/settings.json` valgono per ogni progetto e ogni sessione: sono una scelta dell'utente, a suo rischio, e vanno proposte solo se le chiede. Non modificare nessun file: le regole le aggiunge l'utente da sé, e se non le aggiunge risponde a una domanda per ogni dominio nuovo.

5. **Token delle bacheche.** Lancia `<programma> board token status` (`<programma>` è il comando intero della riga **Programma**, cioè l'interprete più il percorso) e riporta la riga che stampa. Con `token delle bacheche: presente` non serve altro. Con `token delle bacheche: assente` o `token delle bacheche: non sicuro (<motivo>)` mostra all'utente questi passi, senza eseguirne nessuno:
   - nelle impostazioni per sviluppatori di GitHub, sotto **Tokens (classic)**, crea un token classico con gli scope `project` e `repo` e una scadenza: un token a grana fine non dà accesso ai Projects di un utente, e senza `repo` GitHub non mette sulla bacheca le issue di un repo privato. Di' all'utente la conseguenza: chi prende il file del token prende l'accesso pieno a tutti i suoi repo, e la sola difesa sono i permessi del file;
   - in un terminale a parte, non in questa chat, lancia `<programma> board token set` e incolla il token quando lo chiede: non compare mentre lo scrivi e finisce in un file che legge solo il suo utente;
   - mai incollare il token nella chat: se succede, revocalo su GitHub e rifallo;
   - con `non sicuro (<motivo>)` il file o la sua cartella hanno una forma o dei permessi sbagliati: con `symlink` o `mode` `board token set` riscrive il file come serve; con `not_file` (una cartella al posto del file), `dir`, `dir_mode` o `owner` (del file o della cartella) va sistemato prima il percorso a mano.
   Quando il token scade, l'avvio di sessione dice `coda ferma: token rifiutato`: si rifà il token e lo si salva di nuovo con `<programma> board token set`. Senza token tollgate funziona come prima, senza bacheche: questo passo non blocca il setup.

6. **Avvisi su Telegram.** Lancia `<programma> board telegram status` e riporta la riga che stampa. Con `avvisi Telegram: attivi` non serve altro. Con una riga `spenti (…)` o `non sicuri (…)`:
   - di' all'utente che gli avvisi sono facoltativi: quando un lavoro aspetta lui, tollgate gli assegna già l'issue su GitHub; con Telegram riceve anche un messaggio dopo 2 minuti;
   - se li vuole, rimandalo alla sezione «Telegram» di `docs/uso/bacheche.md` (nella cartella del plugin, `<radice>/docs/uso/bacheche.md`), con i passi da fare da sé, uno per volta: un bot nuovo solo per tollgate con @BotFather, poi `board telegram set` e `board telegram chat` in un suo terminale, non in questa chat, poi di nuovo `board telegram status`. Non eseguire nessuno di quei passi;
   - se la riga dice che manca il token delle bacheche, o che non è sicuro, prima va sistemato il passo 5: senza token nessun avviso parte;
   - con `non sicuri (<motivo>)` il file della chiave o della chat, o la loro cartella, hanno una forma o dei permessi sbagliati: con `symlink` o `mode` `board telegram remove` e poi `board telegram set` e `board telegram chat`, nel suo terminale, riscrivono i file come servono; con `not_file` (una cartella al posto del file), `owner`, `dir` o `dir_mode` va sistemato prima il percorso a mano. Non eseguire nessuno di quei passi;
   - Non incollare mai la chiave nella chat di Claude: se succede, si crea un bot nuovo (o si revoca la chiave con @BotFather) e si rifanno i passi.
   Questo passo non blocca il setup.

Non eseguire altri comandi oltre a `board token status` e `board telegram status` e non scrivere in `~/.claude/`.
