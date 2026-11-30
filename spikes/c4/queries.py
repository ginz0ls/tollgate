"""I documenti GraphQL e i percorsi REST della sola sonda di C4a (decisione 24), accanto a quelli del prodotto.

`C4_DOCUMENTS` (i documenti del prodotto, `tollgate_core.ghqueries.GRAPHQL`, più `PROBE_GRAPHQL`) è l'elenco esatto
che il profilo `c4` della guardia ammette; `C4_REST` e `C4_CLIENT` fanno lo stesso per i percorsi REST e per il `gh`
di ogni nome. Le stesse regole del prodotto: ogni dato è una variabile, ogni variabile di tipo `ID` finisce in `Id`.

- `C4UpdateStatus` (S2, S3): le opzioni del campo `Status` del Project della sonda, con o senza i loro `id`.
- `C4Link` (S10): il Project della sonda collegato al repo di prova.
- `C4Aliased` (S7): due mutazioni con alias in un documento; la seconda fallisce apposta (un id di Project dove
  serve quello di una bozza), per vedere ordine ed esito parziale.
- `C4RepoChecks` (S16, S17): una lettura del repo di prova, con il `gh` dell'agente.
- `C4ProjectChecks` (S1, S2, S3): una lettura del Project della sonda, con il token delle bacheche. Due documenti
  distinti e non uno con due parti: un errore di scope può far fallire un documento intero.
- `C4DeleteProject` (S15 e `pulisci`): cancella un Project che la sonda ha creato e registrato.

`PROBE_REST`: chiudere issue e PR, i sotto-issue e le dipendenze da togliere in `pulisci`, il ramo `c4-probe-1`, il
file `c4-probe.txt` su quel ramo, la PR. Si riempiono come `ghqueries.REST`; `{id}` è l'`id` REST di un'issue,
`{branch}` il nome di un ramo."""
import os
import sys

_BIN = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "bin")
if _BIN not in sys.path:
    sys.path.insert(0, _BIN)

from tollgate_core import ghqueries  # noqa: E402

C4_UPDATE_STATUS = """mutation C4UpdateStatus($fieldId: ID!, $options: [ProjectV2SingleSelectFieldOptionInput!]) {
  updateProjectV2Field(input: {fieldId: $fieldId, singleSelectOptions: $options}) {
    projectV2Field {
      ... on ProjectV2SingleSelectField { id options { id name color description } }
    }
  }
}"""

C4_LINK = """mutation C4Link($projectId: ID!, $repositoryId: ID!) {
  linkProjectV2ToRepository(input: {projectId: $projectId, repositoryId: $repositoryId}) {
    repository { id }
  }
}"""

C4_ALIASED = """mutation C4Aliased($projectId: ID!, $firstTitle: String!, $draftIssueId: ID!, $secondTitle: String!) {
  first: addProjectV2DraftIssue(input: {projectId: $projectId, title: $firstTitle}) {
    projectItem { id content { ... on DraftIssue { id } } }
  }
  second: updateProjectV2DraftIssue(input: {draftIssueId: $draftIssueId, title: $secondTitle}) {
    draftIssue { id }
  }
}"""

C4_REPO_CHECKS = """query C4RepoChecks($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef { name target { ... on Commit { oid statusCheckRollup { state } } } }
    pullRequests(states: OPEN) { totalCount }
  }
}"""

C4_PROJECT_CHECKS = """query C4ProjectChecks($projectId: ID!, $field: String!) {
  node(id: $projectId) {
    ... on ProjectV2 {
      public
      field(name: $field) {
        ... on ProjectV2SingleSelectField { id options { id name color description } }
      }
      items(first: 100) {
        nodes {
          id
          content { ... on Issue { number state } }
          fieldValueByName(name: $field) {
            ... on ProjectV2ItemFieldSingleSelectValue { name optionId }
          }
        }
      }
    }
  }
}"""

C4_DELETE_PROJECT = """mutation C4DeleteProject($projectId: ID!) {
  deleteProjectV2(input: {projectId: $projectId}) {
    projectV2 { id }
  }
}"""

PROBE_GRAPHQL = {
    "C4UpdateStatus": C4_UPDATE_STATUS,
    "C4Link": C4_LINK,
    "C4Aliased": C4_ALIASED,
    "C4RepoChecks": C4_REPO_CHECKS,
    "C4ProjectChecks": C4_PROJECT_CHECKS,
    "C4DeleteProject": C4_DELETE_PROJECT,
}

_REPO = "repos/{owner}/{name}"

PROBE_REST = {
    "issue_close": ("PATCH", _REPO + "/issues/{number}"),
    "sub_issue_remove": ("DELETE", _REPO + "/issues/{number}/sub_issue"),
    "blocked_by_remove": ("DELETE", _REPO + "/issues/{number}/dependencies/blocked_by/{id}"),
    "ref_create": ("POST", _REPO + "/git/refs"),
    "ref_delete": ("DELETE", _REPO + "/git/refs/heads/{branch}"),
    "file_put": ("PUT", _REPO + "/contents/c4-probe.txt"),
    "pull_create": ("POST", _REPO + "/pulls"),
    "pull_close": ("PATCH", _REPO + "/pulls/{number}"),
}

PROBE_CLIENT = {
    "C4UpdateStatus": "board",
    "C4Link": "board",
    "C4Aliased": "board",
    "C4RepoChecks": "agent",
    "C4ProjectChecks": "board",
    "C4DeleteProject": "board",
    **{name: "agent" for name in PROBE_REST},
}

if set(PROBE_GRAPHQL) & set(ghqueries.GRAPHQL) or set(PROBE_REST) & set(ghqueries.REST):
    raise ImportError("un nome della sonda copre un nome del prodotto")

C4_DOCUMENTS = {**ghqueries.GRAPHQL, **PROBE_GRAPHQL}
C4_REST = {**ghqueries.REST, **PROBE_REST}
C4_CLIENT = {**ghqueries.CLIENT, **PROBE_CLIENT}
