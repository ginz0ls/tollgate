# Task 1 — La forma delle dipendenze: ri-revisione del giro 1 di correzione

Commit rivisto: `6584c9e` (pacchetto `review-8719fe4..6584c9e.diff`). Ri-revisore: Fable. Sola lettura; suite non rilanciata.

Prova mirata, per tre dubbi precisi, su una copia `git archive 6584c9e` in `/tmp/tollgate-rev-XXXXXX` (cancellata alla fine), con `python3 -B`:
- **Dubbio: `rstrip()` non rende gli stessi titoli del vecchio `(\S.*?)\s*$`.** Confronto fra la regex vecchia e la nuova più `rstrip()` su tutti i 29 caratteri che `str.isspace()` o `\s` riconoscono, in cinque posizioni ciascuno: 0 differenze.
- **Dubbio: `dopo\s*` di M1 ha introdotto un nuovo percorso lento.** Righe da 200.000 caratteri: spazi nel titolo 0,001 s; `(dopo` più spazi senza cifra 0,003 s; `(` più spazi senza «dopo» 0,002 s; le due forme ripetute 0,003 s; `(dopo 1…)` non in fondo ripetuto 0,003 s; `(dopo 1` più 200.000 spazi `)` 0,002 s; 200.000 zeri prima di una cifra 0,004 s; 200.000 dipendenze `1,` 0,06 s (rifiuto «ripetuta»). Tutto lineare.
- **Dubbio: `_items` ha cambiato tipo di ritorno e un altro chiamante si rompe.** Nella copia `_items` di `specdoc` è usato solo in `specdoc.py:49` e `:86`; l'`_items` di `models.py:92` è un'altra funzione.
- Sulla stessa copia: `python3 -B -m unittest tests.test_specdoc` e `python3.11 -B -m unittest tests.test_specdoc` → 17 test, OK su entrambi.

Il report nomina i test che coprono ogni modifica e ne mostra l'esito (RED con i quattro fallimenti attesi e il `timeout` sul caso quadratico, GREEN a 17 e a 255 test sui due interpreti). Ciò che afferma corrisponde al diff.

### Verdetti sui rilievi

**I1 — `_ITEM` quadratico su una serie di spazi nel titolo** — INDIRIZZATO.
`bin/tollgate_analysis/specdoc.py:15` è ora `^(\d+)\.\s+(\S.*)$`, senza la coppia pigro più `\s*$`; il titolo si ripulisce con `.rstrip()` in `_items` (`specdoc.py:43`), da cui passano sia `slice_titles` (`:49`) sia `slice_entries` (`:86`). Misurato: la riga `2. a` + 200.000 spazi + `b` si legge in 0,001 s (prima 16.000 spazi valevano 1 s). Il test dei tempi ha il caso chiesto, con il titolo asserito uguale per `slice_titles` e per `slice_entries` (`tests/test_specdoc.py:128-134`). I titoli sono gli stessi di prima (prova sopra).

**M1 — `(dopo  1)` con più spazi o una tabulazione restava nel titolo** — INDIRIZZATO, secondo la decisione del controller.
`specdoc.py:19` è `\(\s*dopo\s*([0-9][^()]*)\)$` con `re.IGNORECASE`; il commento di `:16-18` dice «spazi liberi». Verificato: `(dopo  1)`, `(dopo\t1)`, `(dopo1)`, `(DOPO   1 )` e la forma con lo spazio non separabile danno `after == (1,)` e il titolo `B`. Nessuna ripetizione annidata, tempi lineari.

**M2 — mancavano i test dei bordi dell'annotazione** — INDIRIZZATO.
`tests/test_specdoc.py:74-77`: `(dopo1)`, `(dopo  1)`, `(dopo\t1)` sono annotazioni. `:100`: `3. Pulizia (dopo 2 settimane)` è un rifiuto «non è valida».

**M3 — due messaggi poco precisi** — INDIRIZZATO, secondo la decisione del controller.
- `specdoc.py:70`: il messaggio è esattamente «la fetta 1 non può avere dipendenze» (verificato alla lettera; il test lo àncora con `^…$`, `test_specdoc.py:99`).
- `specdoc.py:73-74`: `d = p.lstrip("0")`, poi le cifre si contano su `d`. `(dopo 0002)` e `(dopo 002)` valgono entrambe 2 (`test_specdoc.py:78-79`); `(dopo 0000)` resta un rifiuto «fra 1 e k-1» (`:101`), perché `d` vuoto vale 0; un numero di più di tre cifre vere resta rifiutato senza chiamare `int()`.

### Danni nuovi nel diff della correzione

Nessuno.

### Osservazioni fuori ambito

- **`specdoc.py:12`, `_H2 = ^## (.+?)\s*$`: stessa forma quadratica di I1, su una riga di titolo `##`.** Non toccata dal diff, preesistente. `slice_entries` e `slice_titles` passano da `_sections`, che applica `_H2` a ogni riga fuori dai recinti. Misurato sulla copia con `## a` + n spazi + `b`: n = 4.000 → 0,08 s; 8.000 → 0,32 s; 16.000 → 1,2 s. Il requisito «una riga enorme non rallenta il parser» resta quindi scoperto per le righe `##`, anche se il rilievo I1 (che nominava solo `_ITEM`) è chiuso. Correzione uguale: `^## (.+)$` più `rstrip()` sul gruppo. Decide il controller se farla in questo task o metterla in `carry.md`.
- Dopo M3 il numero di voce e la dipendenza trattano gli zeri iniziali in modo diverso: la voce `0002.` è un errore di numerazione (`len(num) <= 3`, `specdoc.py:89`, riga non toccata), la dipendenza `(dopo 0002)` vale 2. Entrambe le scelte sono difendibili; da dire nei documenti del Task 12 se si vuole.
- La forma con lo spazio non separabile, nominata in M1, funziona ma non ha un test suo.

### Verdetto

**Giro di correzione:** Tutti i rilievi indirizzati, nessun danno nuovo Critical/Important.
