## Le scritture verso GitHub (C5)

Unico produttore nuovo `tollgate_core/slicing.py` (`COVERED_PRODUCERS`); le schede delle fette le mette `boards` (già coperto). Ogni payload passa da `submit` e di nuovo da `check` prima dell'invio. Client `agent` per tutte.

| `kind` | Contenuto | `issue` e `work` di `submit` | Chiave, ripetizione | Operazione | «Non va mai» e canarini |
|---|---|---|---|---|---|
| `issue` (C4a) | `title` (titolo della fetta, `title`), `body` (testo fisso), `slot` = `fetta <k>` | N, lavoro madre | (`slot`), `keep` | `create_issue`, con `_own_repo` | il titolo passa dal filtro; ripiego `Fetta k di n`; `test_slicing_canaries` |
| `sub_issue` (C4a) | `parent` N, `child` Sk | N, lavoro madre | (`parent`, `child`), `keep` | `link_sub_issue`, con `_own_repo` | solo numeri |
| `blocked_by` (C4a) | `issue` Sk, `blocking` Sj | N, lavoro madre | (`issue`, `blocking`), `keep` | `add_blocked_by`, con `_own_repo` | solo numeri |
| `parent_close` (nuovo) | `issue` N, `child`, `n` | issue del lavoro unito, quel lavoro | (`issue`, `child`), `keep` | `close_parent`, `read_first`, con `_own_repo` | solo numeri; risultato solo `closed`, `reason`, conteggi |
| `field_value` (C4b) | `Status` = `Da fare` sulla scheda di Sk (k ≥ 2) nella bacheca di progetto, e lo `Status` della madre copiato sulla scheda di S1 (la scheda si crea come in C4b, da `set_field`) | N, lavoro madre (da `boards.submit_card`) | come C4b | come C4b | come C4b |
