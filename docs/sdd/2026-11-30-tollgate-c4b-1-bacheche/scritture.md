<!-- copiato da docs/superpowers/plans/2026-11-30-tollgate-c4b-bacheche.md, righe 263-274 -->

## Le scritture verso GitHub e verso Telegram (C4b)

Unico produttore nuovo `tollgate_core/boards.py` (`COVERED_PRODUCERS`); `board_cli` e `ghdrain` restano in `QUEUE_READERS`; `telegram` non importa `ghqueue`. Ogni payload passa da `submit` e di nuovo da `check` prima dell'invio.

| `kind` | Parte | Contenuto | Chiave, ripetizione | Operazione, client | «Non va mai» e canarini |
|---|---|---|---|---|---|
| `field_value` (C4a) | 1 | `project`, `target` = `issue`, `issue`, `field`, `value` | come C4a, `replace` | `set_field` con riparazione da sé e controllo dell'account; `board`, `agent` | valori da `card_values`: elenchi chiusi, numeri, `AAAA-MM-GG HH:MM`, `#<n>`; mai titoli di task, rilievi, ruling, note, veti, blocchi, percorsi; `test_boards_canaries` |
| `repo_card` | 1 | `main`, `repo`, `phase` (etichetta o vuota), `last` (`stamp`), `tick` (ultimo evento che non è `sync`) | (`main`), `replace`, gruppo del repo | `update_repo_card`; `board`, `agent` | il nome del repo come titolo della bozza (rifiutato e ricordato se coincide col nome utente o della macchina); corpo = link di github.com |
| `assignee` (C4a) | 2 | `issue`, `on` | come C4a | `prepare` (il «prima», salvato prima di scrivere) e `set_assignee`; `agent` | solo numeri |
| `align` | 2 | `project` (facoltativo), `issue`, `status` (facoltativo), `machine` (facoltativo), `tick` | (`issue`), `replace`, O2 | `ghops.align`; `board`, `agent`; risultato solo codici | `test_align_result_has_only_codes` |
| `notify` | 2 | `issue`, `reason`, `episode` | (`issue`), `replace`, canale `telegram`, `next_at` + 120 s; saltata → `done` non mandata | `telegram.notify`, dal notificatore | frase fissa + link; `check_text`; `test_notify_canaries` |
