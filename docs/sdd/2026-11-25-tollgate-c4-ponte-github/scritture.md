## Le scritture verso GitHub (decisione 15)

| Operazione (`ghops`) | Client | Ripetizione, secondo GitHub | Strategia |
|---|---|---|---|
| `find_or_create_project(cl, title)` | board | `createProjectV2` ripetuto: la pagina non lo dice (S5) | prima `viewer.projectsV2(query: $title)` e confronto esatto del titolo; poi crea |
| `find_or_create_field(cl, project, name, data_type, options)` | board | `createProjectV2Field` ripetuto: non detto | prima `field(name:)`; poi crea, con `color: GRAY` e `description: ""` in ogni opzione |
| `add_item(cl, project, repo, issue)` | agent per leggere `node_id`, board per aggiungere | restituisce l'elemento esistente (pagina dell'API) | si ripete senza controllo |
| `upsert_draft(cl, project, key, title, body)` | board | `addProjectV2DraftIssue` ripetuto crea una seconda scheda (S9) | prima la scheda con il marcatore nel corpo e `creator` = `viewer` del token tra gli elementi; poi crea, o aggiorna titolo e corpo se diversi |
| `set_field(cl, project, target, ref, field, value)` (`ref`: il numero dell'issue, o per `target = "draft"` `Target.ref_key`, la chiave della voce `draft` che `ghdrain` calcola con `ghqueue.item_key("draft", repo_key, issue, {"project": …})`; `ghops` ne usa solo `marker("draft", ref_key)` e non conosce il formato della chiave) | board | imposta un valore: ripeterlo dà lo stesso stato | si ripete senza controllo |
| `set_assignee(cl, repo, issue, on)` (tipo `assignee`) | agent (`viewer.login` e REST) | `POST assignees` aggiunge senza sostituire e ignora in silenzio; `DELETE` toglie | si ripete; con `on` la risposta deve contenere il login, altrimenti `rejected` |
| `create_issue(cl, repo, key, title, body)` | agent | `POST issues` ripetuto crea un doppione (`github.py:185`, `:209`) | prima le ultime 100 issue per data di creazione con il marcatore nel corpo e l'autore = `viewer` dell'agente (S22); poi crea |
| `link_sub_issue(cl, repo, parent, child)` | agent | `POST sub_issues` ripetuto: non detto (S11) | prima `GET sub_issues` (tutte le pagine); poi `POST` con l'`id` della figlia |
| `add_blocked_by(cl, repo, issue, blocking)` | agent | `POST blocked_by` ripetuto: non detto (S12) | prima `GET blocked_by` (tutte le pagine); poi `POST` con l'`id` |
| `comment(cl, repo, issue, key, body)` | agent | `POST comments` ripetuto crea un doppione (`github.py:185`) | prima tutti i commenti (tutte le pagine) con il marcatore e l'autore = `viewer` dell'agente; poi crea |
| `repo_counts(cl, owner, name)`, `viewer(cl, client)` | agent; il client chiesto | letture | si ripetono; `viewer` una volta per svuotamento (`cache`) |

