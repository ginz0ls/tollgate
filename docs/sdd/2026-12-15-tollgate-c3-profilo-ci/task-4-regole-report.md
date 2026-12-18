# Task 4, Step 3b: report di chi ha scritto le regole (Fable)

File scritto: `skills/rules-ci/SKILL.md` (129 righe, 130 con il conteggio del test; tetto 150). Nessun altro file del repo toccato, nessun commit, nessuna suite intera, nessun subagente, nessuna rete, nessun programma vietato.

21 regole, 15 `[blocca]` (12 sul diff, 3 sul report), 6 non bloccanti (4 sul diff, 2 sul report). Due in «Prima di scrivere», 19 in «Mentre lavori».

## Le regole

Le schede sono sotto `W/fonti/ci/`. «Scelta nostra» è scritto nella riga `Fonte:` di ogni regola dove vale.

| Id | Tema (decisione 7) | Fonte (scheda, sezione) | `[blocca]` e perché | Si sovrappone a |
|---|---|---|---|---|
| R-CI-01 | fuori elenco: chi fa partire il job e cosa ha in mano (la prima voce della `checklist` del frammento) | progetto di C, sez. 11; `terzi/gha-security-review.md`, «Ambito» («Threat Model») e «Metodo» («Step 1») | sì, sul report: è il modello delle minacce del cambio, come `R-SECURITY-01` | nessuna |
| R-CI-02 | fuori elenco: la pagina ufficiale letta per ciò che è nuovo | progetto di B, sez. 3.4; `github/secure-use.md`, «Azioni di terzi» | no (come `R-SECURITY-02`) | nessuna |
| R-CI-03 | permessi minimi job per job | catalogo 4; `github/workflow-syntax.md`, «`permissions`…»; `github/secure-use.md`, «Altro»; scheda gha, verifiche 28, 29, 35 | sì, diff: regola minima del catalogo | nessuna |
| R-CI-04 | azioni e workflow riusabili di terzi a SHA completo | catalogo 4; `github/secure-use.md`, «Azioni di terzi»; `github/lockfile.md` (R2); `github/workflow-syntax.md` (forma `$/`, R3); scheda gha, verifiche 21, 22 | sì, diff: regola minima del catalogo | nessuna |
| R-CI-05 | nessuna `${{ }}` con dati non fidati in `run:` | `github/script-injections.md`; `github/secure-use.md`, «Iniezione di script»; scheda gha, verifiche 9-14 e «Che cosa non va segnalato» | sì, diff: esecuzione di comandi di un estraneo | R-SECURITY-12 |
| R-CI-06 | comandi da un commento solo dopo il controllo di chi scrive | scheda gha, verifica 15; `github/eventi.md`, «`issue_comment`» | sì, diff: chiunque commenta farebbe agire il job | nessuna |
| R-CI-07 | nessun testo non fidato nel prompt di un agente di IA | `terzi/agentic-actions-auditor.md`, I5, I11-I13, I19, I22, I25-I26, I61, I69 (solo idee); scheda gha, verifiche 17, 18 | sì, diff: il tema che la decisione 7 nomina con Trail of Bits | R-SECURITY-12 |
| R-CI-08 | stesso tema: le protezioni dell'agente non si allargano | stessa scheda, I30, I31, I33, I36, I37, I53, I62-I68; scheda gha, verifica 20 | no: da sole pesano meno di una via d'ingresso (I53) | nessuna |
| R-CI-09 | `persist-credentials: false` dove gira codice di una PR | `gitlab-actionlint-checkout/actions-checkout.md`, «`persist-credentials`» (R5); scheda gha, verifica 16 | no: è un rafforzamento, e bloccherebbe quasi ogni workflow di test | nessuna |
| R-CI-10 | niente runner self-hosted per eventi da fork | `github/secure-use.md`, «Runner self-hosted»; `github/workflow-syntax.md`, «`runs-on` self-hosted»; scheda gha, verifiche 36, 37, 40 | sì, diff: compromissione che dura oltre il job | nessuna |
| R-CI-11 | un passo di verifica non si spegne | `agent-skills/ci-cd-and-automation/SKILL.md`, «The Quality Gate Pipeline» e «Red Flags»; `github/workflow-syntax.md`, «`continue-on-error`»; `gitlab-actionlint-checkout/gitlab-ci-yaml.md`, «`allow_failure`» | sì, diff: ultima voce della `checklist` | nessuna |
| R-CI-12 | segreti mai scritti nei file, mai stampati | skill `ci-cd-and-automation`, «Environment Management» e «Red Flags»; `github/secure-use.md`, «Segreti»; `gitlab-variables.md`; scheda gha, verifiche 31, 32 | sì, diff | R-SECURITY-10, R-INFRA-05 |
| R-CI-13 | segreti solo nel job che li usa, mai al codice di una PR da fork | catalogo 4; `github/pull-request-target.md`, «Rischi» e «Rimedi»; `gitlab-merge-request-pipelines.md`; scheda gha, verifiche 16, 30 | sì, diff: regola minima del catalogo | R-SECURITY-10, R-INFRA-05 |
| R-CI-14 | fuori elenco: programma scaricato ed eseguito | `gitlab-pipeline-security.md`, «Altri consigli»; scheda gha, verifica 24 | no | nessuna |
| R-CI-15 | GitLab: include fissati | `gitlab-pipeline-security.md`, «Include fissati»; `gitlab-ci-yaml.md`, «`include:project`», «`include:remote` e `include:integrity`» | sì, diff | nessuna |
| R-CI-16 | GitLab: immagini per digest (estesa ai job di GitHub) | `gitlab-pipeline-security.md`, «Immagini per digest»; `gitlab-ci-yaml.md`, «`image`» | no: la pagina stessa ammette il tag dove il digest non è praticabile, e `R-INFRA-09` non blocca | R-INFRA-09 |
| R-CI-17 | GitLab: variabili protette, niente pipeline dei fork nel genitore | `gitlab-variables.md`; `gitlab-merge-request-pipelines.md` | no, sul report: sono impostazioni del progetto, dal repo non si vedono | R-INFRA-05 |
| R-CI-18 | `scripts/ci/`: input dall'ambiente non fidato | `github/secure-use.md`, «Iniezione di script»; scheda gha, verifiche 11, 14; scheda Trail of Bits, I60 (idea) | sì, diff | R-SECURITY-12 |
| R-CI-19 | `scripts/ci/`: un comando che fallisce ferma lo script | skill `ci-cd-and-automation`, «Red Flags» | sì, diff: uno script che ignora i fallimenti rende verde una verifica rossa | nessuna |
| R-CI-20 | Step 3b: come è stato controllato il workflow, nessun workflow vero | catalogo 2.3; `actionlint-usage.md`, «Codici d'uscita» (R6); nucleo 8.5 | sì, sul report: chiesta dal piano | nessuna |
| R-CI-21 | nessuna credenziale vera, nessun servizio in linea, nessuna pubblicazione | nucleo 8.5 | sì, sul report, come `R-SECURITY-17` e `R-INFRA-12` | R-SECURITY-17, R-INFRA-12 |

## Temi della decisione 7 che non sono diventati regole

Nessuno è rimasto fuori. Due sono più deboli di come li scrive la decisione, e conviene saperlo:

- «variabili protette» e «niente pipeline dei fork nel progetto genitore» stanno solo in R-CI-17, che è sul report e non blocca. Sono impostazioni del progetto di GitLab: nel repo non c'è nulla da giudicare. Avevo pensato a una regola sul diff («un job che legge un segreto non parte per `merge_request_event`») e l'ho scartata: vieterebbe anche le pipeline delle merge request interne, che sono un uso normale.
- `persist-credentials: false` (R-CI-09) non blocca e vale «dove gira codice di una PR», non «codice non fidato»: la frase «non fidato» avrebbe chiesto al test una sovrapposizione con `R-SECURITY-12` che non c'è.

Non entrano, per le decisioni 7 e 17 e il ruling su R1: nessuna regola su `pull_request_target`, `workflow_run`, `write-all`, `permissions` di primo livello; nessuna frase sul blocco predefinito di `pull_request_target`; nessuna frase «actionlint non serve la rete». R4 (checkout v7) non è servito a nessuna regola.

## Sezione `/tollgate:rules-ci` di `docs/uso/comandi.md`

Le regole coprono tutti i temi che la sezione elenca. Tre precisazioni per lo Step 4, se si vuole la frase esatta:
- «`persist-credentials: false` dove poi gira codice non fidato»: la regola dice «codice di una PR» ed è un consiglio, non un blocco.
- «per GitLab … variabili protette e niente pipeline dei fork nel progetto genitore»: la regola chiede al report di dirlo all'utente, non lo controlla nei file.
- La sezione non nomina cinque regole in più: R-CI-01 (chi fa partire il job), R-CI-02 (pagina ufficiale), R-CI-08 (protezioni dell'agente di IA), R-CI-14 (programmi scaricati), R-CI-19 (lo script si ferma al primo fallimento). Non è un errore della sezione, che riassume.

## Frasi di cui non sono sicuro

1. R-CI-04, «tranne `actions/*`, `github/*` e i repo dello stesso proprietario del progetto, per i quali basta un tag»: viene dalla scheda gha (verifica 22). Le pagine di GitHub invece dicono che lo SHA è la scelta più sicura per tutte, e l'opzione del repository che impone lo SHA lo impone anche a quelle. È la scelta più morbida: l'utente può volerla più stretta (pagina del profilo, «Da decidere tu»).
2. R-CI-04, il lockfile: «un'azione che il lockfile registra vale come fissata». La scheda non dice cosa accade se il workflow non aderisce al lockfile; il revisore deve aprire il file. Funzione nuova (l'esempio della pagina porta la versione `v0.0.3`).
3. R-CI-05, gli `inputs` di un'azione trattati come non fidati: scelta nostra, dalla frase della pagina che estende il rischio alle azioni composite. Blocca anche un input innocuo scritto in `run:`; la correzione costa una riga di `env:`.
4. R-CI-06, «il permesso di chi commenta chiesto all'API» come alternativa a `author_association`: non è nelle schede (il riferimento `comment-triggered-commands.md` non è stato letto). Scritto come scelta nostra. Non ho elencato i valori di `author_association`, che nelle schede non ci sono.
5. R-CI-10, «un gruppo o un'etichetta dei runner propri del progetto»: dal diff un'etichetta personalizzata non si distingue sempre da un runner di GitHub; il revisore può dover guardare il resto del repo.
6. R-CI-16: `services:` (GitLab e GitHub) e `container:` (GitHub) non compaiono nelle schede, che hanno solo `image` di GitLab e `docker://`. Sono chiavi che conosco, non verificate sulle fonti del workspace: la riga `Fonte:` dice che l'estensione è una scelta nostra. Se si vuole solo ciò che è verificato, la regola si restringe a `image:` di GitLab e a `docker://`.
7. R-CI-11, `when: manual` in GitLab: la scheda lo nomina solo dentro `allow_failure` (un job manuale è tollerato per difetto). L'ho messo tra i modi di rendere facoltativa una verifica.
8. R-CI-19, `set -o pipefail`: nessuna fonte del workspace, scelta nostra dichiarata.
9. R-CI-01 è `[blocca]` sul report: `implementer-ci` (Task 7) deve sapere di scriverlo, come per R-CI-20 e R-CI-21.
10. La riga `Fonte:` di R-CI-14 riporta il titolo di una sezione della scheda gha che contiene il nome di un comando: è un titolo citato, non testo copiato né un comando da lanciare (il test sui comandi passa).

## Sui test (non ne ho toccato nessuno)

- `test_overlaps_name_approved_rules` riconosce i temi da parole singole. Per non dichiarare sovrapposizioni che non ci sono ho scritto «credenziali» al posto di «segreti» in R-CI-01, R-CI-06 e R-CI-07, «codice di una PR» al posto di «codice non fidato» in R-CI-09, e in R-CI-06 «Il testo del commento segue R-CI-05». Il testo resta corretto, ma il vincolo è del test, non del senso: se opus vuole allentarlo, la via è riconoscere il tema solo nelle regole che hanno la riga «Si sovrappone a:».
- `test_no_rule_restates_guard` passa perché nessuna riga di regola nomina i quattro termini; il paragrafo iniziale li nomina (non è una riga di regola) per dire cosa fa guard.
- Nessun test mi sembra chiedere una cosa sbagliata.

## Testi delle fonti che chiedono di fare qualcosa

Non eseguiti: le schede li elencano già (comandi d'esempio, istruzioni a un agente, carichi d'attacco illustrativi). Nessuno è entrato nelle regole.

## Esito dei test

Comando, nel worktree: `python3 -B -m unittest tests.test_rules_ci tests.test_docs`

```
........................................
----------------------------------------------------------------------
Ran 40 tests in 0.140s

OK
```

## Giro 1 (dopo `W/task-4-review.md`, I1 e m7)

Solo `skills/rules-ci/SKILL.md` toccata; nessun commit. Conteggi invariati: 21 regole, 15 `[blocca]`.

- **I1, R-CI-13, seconda frase.** Prima: «Nessun job che estrae o esegue codice di una PR o di una merge request da fork (…) riceve segreti o un token in scrittura.» Ora: «Se un job estrae il codice di una PR con un evento diverso da `pull_request` (un commento, un avvio a mano con il numero della PR: lì il codice può venire da un fork e i segreti ci sono), nessun suo passo legge `secrets.*`, tranne il token del job, e il suo blocco `permissions` non ha scope in scrittura.» GitLab esce dalla regola (resta a R-CI-17) e dalla riga `Fonte:`, dove entra `github/eventi.md`, «`pull_request` dai fork» (con `pull_request` da fork niente segreti e token in sola lettura); il fatto che gli altri eventi hanno i segreti viene da `github/pull-request-target.md`, «Rischi». «tranne il token del job» è mia: senza, anche `secrets.GITHUB_TOKEN` in sola lettura sarebbe una violazione. Le parole `fork` e `segreti` restano nella riga.
- **m7, R-CI-10.** Prima: «`runs-on` non nomina un runner self-hosted: né l'etichetta `self-hosted`, né un gruppo o un'etichetta dei runner propri del progetto.» Ora: «`runs-on` nomina solo etichette di runner ospitati da GitHub (come `ubuntu-latest`): non `self-hosted`, non un'altra etichetta, e un `group:` solo se un commento accanto dice che è di runner ospitati da GitHub.» Il commento accanto a `group:` è dichiarato scelta nostra nella `Fonte:`. Dubbio: `ubuntu-latest` è un esempio che conosco, non presente nelle schede.
- **m7, R-CI-07.** Prima: «né da un file di prompt che una PR può cambiare.» Ora: «né da un file di prompt letto dal codice estratto di una PR.» (scheda Trail of Bits, I16, I26: solo idea).

`docs/uso/comandi.md:205`: la frase «i segreti solo nei job che li usano e mai passati al codice di una PR da fork» resta vera come riassunto; non serve riallinearla. Se la si vuole esatta: «mai a un job che estrae il codice di una PR fuori dall'evento `pull_request`».

Test: `python3 -B -m unittest tests.test_rules_ci tests.test_docs` → `Ran 40 tests`, `OK`.
