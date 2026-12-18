# Task 5, Step 1: terza passata della verifica delle fonti (mirata)

Verificatore in sola lettura (Fable). `F/` sta per `.superpowers/sdd/2026-12-15-tollgate-c3-profilo-ci/fonti/ci/`.

**Metodo.** Letti: la sezione «Giro 2» di `W/task-5-pagina-report.md`, l'ultima riga `Ruling:` di `W/progress.md`, R-CI-13 nella skill di oggi, e in `docs/profili/ci.md` e `docs/profili/verifiche/ci-fonti.md` le parti corrette. Riletti sulle copie i fatti delle frasi nuove. Guardate solo le nove righe `no` di `W/task-5-fonti-2.md` e le frasi nuove del giro 2. Nessuna rete, nessun programma, nessun subagente, nessun altro file scritto.

## Le righe che erano `no`

| Parte | Riga della seconda passata | Com'è ora | Riscontro | Esito |
|---|---|---|---|---|
| (a) | R-CI-13, voce sulla pagina degli eventi: fatto scritto senza condizione | «con `pull_request` da un fork, per impostazione predefinita, i segreti non arrivano e il token è in sola lettura» | `F/github/eventi.md:10`: «Il token è in sola lettura e i segreti non arrivano al runner, tranne `GITHUB_TOKEN`.»; il limite in `F/github/impostazioni-actions-repository.md:29` | ok |
| (c) | riga di R-CI-13 sugli eventi con esito `ok` | la riga porta la voce corretta e la nota che è il comportamento predefinito; la storia del `no` sta nel paragrafo «Seconda passata» | la voce ora regge, quindi `ok` è giusto; il paragrafo dice 14 righe, 13 `ok`, 1 `no`, come la seconda passata | ok |
| (c) | «R-CI-13: il testo non cambia» | «è cambiato il testo e sono cambiate le fonti», con la frase nuova descritta e «Non parla più delle merge request di GitLab» | coincide con la regola di oggi | ok |
| (c) | elenco dei cambi e «Regole tolte»: solo la voce del lockfile | «Due voci sono uscite»: quella del lockfile e quella di R-CI-13 sulle merge request di GitLab, uscita senza un `no`; dette le due cose che la regola non guarda più | coincide con la seconda passata; la tabella ha 55 righe, 54 `ok` e la riga storica `no` | ok |
| (c) | riga 21, ordinali sbagliati delle righe in attesa | frase tolta, sostituita dal paragrafo «Seconda passata» | — | ok |
| (c) | tabella di guard, R-CI-13: «vale anche per GitLab» | «dice quali job di GitHub ricevono i segreti; nomina `pull_request` e il blocco `permissions` del job, che guard non guarda» | `bin/tollgate_analysis/workflows.py`: nessuno dei due è tra i rifiuti | ok |
| (d) | «actionlint legge solo i file» | «actionlint è un analizzatore statico dei file dei workflow» | `F/gitlab-actionlint-checkout/actionlint-readme.md:11`: «è un analizzatore statico dei file di workflow di GitHub Actions» | ok |
| (d) | punto 23, la regola 9 come «buona pratica» di una fonte | la 9: «fermerebbe quasi ogni workflow di test, e la pagina di `actions/checkout` la dà come possibilità, non come raccomandazione»; la buona pratica resta alla 16 | `F/gitlab-actionlint-checkout/actions-checkout.md:31`; `F/gitlab-actionlint-checkout/gitlab-pipeline-security.md:19`. Il primo motivo è nostro e la frase non lo attribuisce a una fonte | ok |
| (d) | «Regole tolte dalla verifica»: la 13 «precisata senza cambiare tema» | «La 13 è stata ristretta: ora guarda solo GitHub, e solo i job che scaricano il codice di una PR con un evento diverso da `pull_request`», con ciò che copriva prima e il rimando al punto 14 | coincide con il diff della regola | ok |

## Le frasi nuove del giro 2

| Dove | Frase | Riscontro | Esito |
|---|---|---|---|
| skill, `Fonte:` di R-CI-13 | «per impostazione predefinita» | come la prima riga sopra; il testo della regola non è cambiato (ruling del controller) | ok |
| pagina, punto 14, il costo aggiunto | un job su `pull_request` resta fuori perché di norma a una PR di un fork GitHub non dà segreti né scrittura; in un repository privato ci sono opzioni che li mandano, e dal diff non si vedono; per GitLab resta solo la regola 17, che non blocca | `F/github/eventi.md:10`; `F/github/impostazioni-actions-repository.md:29`; R-CI-17 nella skill è senza `[blocca]` e sul report | ok |
| pagina, punto 14, la proposta | lasciare spente quelle opzioni; estensione a `pull_request` e a GitLab a richiesta | è una proposta, coerente con la ruling | ok |
| pagina, «Cosa fa già guard», ultima voce | «tabulazioni nel rientro, e … le altre forme del formato YAML che guard non sa leggere con certezza» | `bin/tollgate_analysis/workflows.py`, funzione `problems`: tabulazione di rientro, `<<:`, chiave `?`, collezione a flusso su più righe | ok |
| rapporto, «Regole tolte dalla verifica», secondo capoverso | le due cose che R-CI-13 non guarda più | come il punto 14 | ok |
| rapporto, paragrafo «Seconda passata» | cosa è stato riletto e l'esito | coincide con `W/task-5-fonti-2.md` per la parte (a) e (b) | ok |

Nessuna frase nuova è copiata da una fonte; nessuna citazione nuova supera una riga; nei due file nessun nome utente né percorso assoluto.

## Riepilogo

- Righe che erano `no`: 9 su 9 ora `ok`.
- Frasi nuove del giro 2: 6 su 6 `ok`.
- Nessun `no`.

Resta aperta, per scelta dichiarata e non per errore: R-CI-13 non guarda `pull_request` da fork nei repository privati con le opzioni accese, né GitLab. La ruling lo lascia così e il punto 14 della pagina lo porta all'utente.
