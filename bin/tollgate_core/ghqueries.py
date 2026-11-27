"""I documenti GraphQL e i percorsi REST verso GitHub (C4a, decisione 9): l'unica fonte.

Li usano le operazioni (`ghops`), la sonda (`spikes/c4/probe.py`), la guardia del profilo `c4`
(`spikes/gh-p4/ghguard.py`) e il finto `gh` dei test (`tests/fakegh.py`), che riconosce un
documento dal nome dell'operazione: la sonda prova su GitHub vero proprio i testi che il prodotto
spedisce. Ogni dato è una variabile, e ogni variabile di tipo `ID` ha un nome che finisce in `Id`
(la regola degli id della guardia). Le liste GraphQL leggono 100 elementi per volta con `$after`
fino a `pageInfo.hasNextPage` falso (decisione 15).

`REST` dà il metodo e il modello del percorso, da riempire con `str.format`: `{owner}` e `{name}`
del repo, `{number}` dell'issue, `{page}` della pagina (100 elementi per pagina; `call` usa
`--include`, che non si combina con `--paginate`). `CLIENT` dice quale `gh` usa ogni nome:
`board` (il token delle bacheche), `agent` (il `gh` già autenticato dell'agente) o `any` (i due).
Nessun import: il modulo entra anche nella copia del gate."""

VIEWER = "query Viewer { viewer { id login } }"

FIND_PROJECT = """query FindProject($query: String!, $after: String) {
  viewer {
    projectsV2(first: 100, after: $after, query: $query) {
      nodes { id number title }
      pageInfo { hasNextPage endCursor }
    }
  }
}"""

CREATE_PROJECT = """mutation CreateProject($ownerId: ID!, $title: String!) {
  createProjectV2(input: {ownerId: $ownerId, title: $title}) {
    projectV2 { id number title }
  }
}"""

FIELD_BY_NAME = """query FieldByName($projectId: ID!, $name: String!) {
  node(id: $projectId) {
    ... on ProjectV2 {
      field(name: $name) {
        ... on ProjectV2FieldCommon { id name dataType }
        ... on ProjectV2SingleSelectField { options { id name } }
      }
    }
  }
}"""

CREATE_FIELD = """mutation CreateField($projectId: ID!, $name: String!, $dataType: ProjectV2CustomFieldType!, \
$options: [ProjectV2SingleSelectFieldOptionInput!]) {
  createProjectV2Field(input: {projectId: $projectId, name: $name, dataType: $dataType, \
singleSelectOptions: $options}) {
    projectV2Field {
      ... on ProjectV2FieldCommon { id name dataType }
      ... on ProjectV2SingleSelectField { options { id name } }
    }
  }
}"""

ADD_ITEM = """mutation AddItem($projectId: ID!, $contentId: ID!) {
  addProjectV2ItemById(input: {projectId: $projectId, contentId: $contentId}) {
    item { id }
  }
}"""

PROJECT_ITEMS = """query ProjectItems($projectId: ID!, $after: String) {
  node(id: $projectId) {
    ... on ProjectV2 {
      items(first: 100, after: $after) {
        nodes {
          id
          type
          content {
            ... on DraftIssue { id title body creator { login } }
            ... on Issue { id number }
          }
        }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}"""

ADD_DRAFT = """mutation AddDraft($projectId: ID!, $title: String!, $body: String) {
  addProjectV2DraftIssue(input: {projectId: $projectId, title: $title, body: $body}) {
    projectItem { id content { ... on DraftIssue { id } } }
  }
}"""

UPDATE_DRAFT = """mutation UpdateDraft($draftIssueId: ID!, $title: String, $body: String) {
  updateProjectV2DraftIssue(input: {draftIssueId: $draftIssueId, title: $title, body: $body}) {
    draftIssue { id title body }
  }
}"""

SET_FIELD = """mutation SetField($projectId: ID!, $itemId: ID!, $fieldId: ID!, $value: ProjectV2FieldValue!) {
  updateProjectV2ItemFieldValue(input: {projectId: $projectId, itemId: $itemId, fieldId: $fieldId, \
value: $value}) {
    projectV2Item { id }
  }
}"""

REPO_COUNTS = """query RepoCounts($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    id
    open: issues(states: OPEN) { totalCount }
    closed: issues(states: CLOSED) { totalCount }
  }
  rateLimit { cost }
}"""

GRAPHQL: dict[str, str] = {
    "Viewer": VIEWER,
    "FindProject": FIND_PROJECT,
    "CreateProject": CREATE_PROJECT,
    "FieldByName": FIELD_BY_NAME,
    "CreateField": CREATE_FIELD,
    "AddItem": ADD_ITEM,
    "ProjectItems": PROJECT_ITEMS,
    "AddDraft": ADD_DRAFT,
    "UpdateDraft": UPDATE_DRAFT,
    "SetField": SET_FIELD,
    "RepoCounts": REPO_COUNTS,
}

_REPO = "repos/{owner}/{name}"
_PAGE = "per_page=100&page={page}"

REST: dict[str, tuple[str, str]] = {
    "issue_get": ("GET", _REPO + "/issues/{number}"),
    "issue_create": ("POST", _REPO + "/issues"),
    "issues_recent": ("GET", _REPO + "/issues?state=all&sort=created&direction=desc&per_page=100"),
    "sub_issues_list": ("GET", _REPO + "/issues/{number}/sub_issues?" + _PAGE),
    "sub_issue_add": ("POST", _REPO + "/issues/{number}/sub_issues"),
    "blocked_by_list": ("GET", _REPO + "/issues/{number}/dependencies/blocked_by?" + _PAGE),
    "blocked_by_add": ("POST", _REPO + "/issues/{number}/dependencies/blocked_by"),
    "assignees_add": ("POST", _REPO + "/issues/{number}/assignees"),
    "assignees_remove": ("DELETE", _REPO + "/issues/{number}/assignees"),
    "comments_list": ("GET", _REPO + "/issues/{number}/comments?" + _PAGE),
    "comment_create": ("POST", _REPO + "/issues/{number}/comments"),
    "rate_limit": ("GET", "rate_limit"),
}

CLIENT: dict[str, str] = {
    "Viewer": "any",
    **{name: "board" for name in ("FindProject", "CreateProject", "FieldByName", "CreateField",
                                  "AddItem", "ProjectItems", "AddDraft", "UpdateDraft", "SetField")},
    "RepoCounts": "agent",
    **{name: "agent" for name in REST if name != "rate_limit"},
    "rate_limit": "board",
}
