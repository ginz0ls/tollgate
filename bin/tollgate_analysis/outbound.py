"""Ciò che esce verso GitHub (C4a, decisioni 12 e 19): i tipi di voce della coda, con i loro campi.

Un tipo (`Kind`) dichiara i campi del payload con il loro tipo, quelli obbligatori, quelli che formano la chiave
della voce (`ghqueue.item_key`) e come si comporta una seconda richiesta con la stessa chiave (`upsert`): `replace`
vale l'ultimo stato (bozze, valori dei campi, assegnatari: assegnare e togliere sono un solo tipo con una sola
chiave), `keep` non rifà una creazione. Ogni tipo ha la sua operazione in `ghops.OPS`. C4b e C5 aggiungono qui i
loro tipi, senza migrazione."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

TITLE_MAX = 256
TEXT_MAX = 2000


@dataclass(frozen=True)
class Kind:
    """`fields`: nome del campo -> tipo (`int`, `title`, `titles`, `text`, `date`, `enum:<a>|<b>`, `value`), in sola
    lettura come il resto del tipo."""
    fields: Mapping[str, str]
    required: frozenset
    key_fields: tuple[str, ...]
    upsert: str

    def __post_init__(self):
        object.__setattr__(self, "fields", MappingProxyType(dict(self.fields)))


def _kind(fields: dict[str, str], key_fields: tuple[str, ...], upsert: str, optional: tuple[str, ...] = ()) -> Kind:
    return Kind(fields, frozenset(fields) - frozenset(optional), key_fields, upsert)


KINDS: dict[str, Kind] = {
    "project": _kind({"title": "title"}, ("title",), "keep"),
    "field": _kind({"project": "title", "name": "title", "data_type": "enum:TEXT|NUMBER|DATE|SINGLE_SELECT",
                    "options": "titles"}, ("project", "name"), "keep", optional=("options",)),
    "item": _kind({"project": "title", "issue": "int"}, ("project", "issue"), "keep"),
    "draft": _kind({"project": "title", "title": "title", "body": "text"}, ("project",), "replace"),
    # `issue` serve solo con `target = "issue"`: lo controlla `check` (Task 8).
    "field_value": _kind({"project": "title", "target": "enum:issue|draft", "issue": "int", "field": "title",
                          "value": "value"}, ("project", "target", "issue", "field"), "replace",
                         optional=("issue",)),
    "assignee": _kind({"issue": "int", "on": "enum:yes|no"}, ("issue",), "replace"),
    "issue": _kind({"title": "title", "body": "text", "slot": "title"}, ("slot",), "keep"),
    "sub_issue": _kind({"parent": "int", "child": "int"}, ("parent", "child"), "keep"),
    "blocked_by": _kind({"issue": "int", "blocking": "int"}, ("issue", "blocking"), "keep"),
    "comment": _kind({"issue": "int", "body": "text", "slot": "title"}, ("issue", "slot"), "keep"),
}
