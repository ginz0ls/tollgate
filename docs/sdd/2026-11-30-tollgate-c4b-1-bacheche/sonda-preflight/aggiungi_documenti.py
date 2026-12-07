"""Sonda pre-flight (Task 4): aggiunge alla COPIA di ghqueries cinque documenti con i nomi del piano, per vedere
quali test esistenti cambiano esito. Uso: python3 -B aggiungi_documenti.py <radice della copia>. Mai sul repo."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
assert str(root).startswith("/tmp/tollgate-preflight-"), "solo sulla copia"
sys.path.insert(0, str(root / "spikes" / "c4"))
sys.path.insert(0, str(root / "bin"))
import queries  # noqa: E402

p = root / "bin" / "tollgate_core" / "ghqueries.py"
s = p.read_text(encoding="utf-8")
docs = {
    "SetOptions": queries.C4_UPDATE_STATUS.replace("C4UpdateStatus", "SetOptions"),
    "LinkRepo": queries.C4_LINK.replace("C4Link", "LinkRepo"),
    "FieldOptions": "query FieldOptions($projectId: ID!, $name: String!) {\n  node(id: $projectId) {\n    ... on ProjectV2 {\n"
                    "      field(name: $name) {\n        ... on ProjectV2SingleSelectField { id options { id name color description } }\n"
                    "      }\n    }\n  }\n}",
    "RepoCard": "query RepoCard($owner: String!, $name: String!, $login: String!) {\n  repository(owner: $owner, name: $name) {\n    id\n  }\n}",
    "BoardItems": "query BoardItems($projectId: ID!, $after: String) {\n  node(id: $projectId) {\n    ... on ProjectV2 { items(first: 100, after: $after) { nodes { id } pageInfo { hasNextPage endCursor } } }\n  }\n}",
}
extra = "\nGRAPHQL.update(" + repr(docs) + ")\n"
extra += "CLIENT.update({'SetOptions': 'board', 'LinkRepo': 'board', 'FieldOptions': 'board', 'BoardItems': 'board', 'RepoCard': 'agent'})\n"
p.write_text(s + extra, encoding="utf-8")
print("aggiunti:", ", ".join(docs))
