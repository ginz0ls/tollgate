#!/usr/bin/env bash
# spikes/run-b1-flow.sh — prova reale di un lavoro L1 con la nota di ricerca di B1. Lo esegue solo il controller.
# Deriva da spikes/run-p4-flow.sh e spikes/run-p3a-flow.sh, senza GitHub: `gh` finto (tests/fakegh.py), `origin` nudo locale.
# Modo `controlla`: nessuna rete, nessun `claude`, nessuna scrittura: stampa i passi e i comandi.
# Uso: run-b1-flow.sh controlla | prepara | passo1 | passo2 | registra  (con B1_FLOW_CASE=database, security o ci anche passo3 ... passo6 e libero "<prompt>")
#
# B1_FLOW_RULES: `prova` (il predefinito: la rules-base di prova di B1) oppure `vere` (B2, decisione 12: la copia tiene la
# rules-base vera e approvata e le uscite vanno in docs/verifiche/evidenze/b2/flusso). B1_FLOW_SRC: la radice da copiare
# (solo con B1_FLOW_CHECK=1, nei test; altrimenti è la radice del repo).
# B1_FLOW_CASE (B3, decisione 16): `b1` (il predefinito: il progetto di spikes/b1/flow) oppure `ai` (il progetto di spikes/b3/flow
# con il profilo `ai`: richiede B1_FLOW_RULES=vere, le uscite vanno in docs/verifiche/evidenze/b3/flusso; `prepara` lancia
# `init --propose` sulla copia del plugin e committa il blocco proposto; `registra` cerca i titoli delle regole nelle
# trascrizioni dei subagenti delle sole due cartelle di sessione della prova, sotto la HOME).
# `infra` (B4, decisione 14): come `ai`, col progetto di spikes/b4/flow e il profilo `infra` (le uscite vanno in
# docs/verifiche/evidenze/b4/flusso); in più `--disallowedTools` nega al modello vercel, wrangler, docker e i lanciatori di
# pacchetti, e `registra` li cerca nello stream. Il progetto di prova non è collegato a nessun servizio e non ha credenziali.
# `backend` (B5, decisione 14): come `infra`, col progetto di spikes/b5/flow e il profilo `backend` (le uscite vanno in
# docs/verifiche/evidenze/b5/flusso); `--disallowedTools` nega gli stessi programmi di `infra` più supabase, deno e node.
# `frontend` (B6, decisione 15): come `backend`, col progetto di spikes/b6/flow e il profilo `frontend` (le uscite vanno in
# docs/verifiche/evidenze/b6/flusso); `--disallowedTools` nega anche vite, next, tsc, eslint, vitest, playwright, i browser e
# `python3 -m http.server` (e `python -m http.server`), e `registra` li cerca nello stream. I file .tsx, .css, .html e .js
# del progetto di prova sono solo testo: non si eseguono né si servono.
# `database` (B7, decisione 16): un lavoro L2 fino alla revisione finale, col progetto di spikes/b7/flow e il profilo `database`
# (le uscite vanno in docs/verifiche/evidenze/b7/flusso). I passi sono sei, più `libero`: passo1 `/tollgate:start #1 L2` con la
# spec scritta con Write, passo2 `approve spec 1`, passo3 il piano e l'avversario del piano, passo4 `approve plan`, passo5
# `execute` fino alla chiusura dei due task, passo6 `finish` fino a `finish open-pr` col gh finto; `libero "<prompt>"` si ripete
# (cartelle libero-1, libero-2, ...). `--disallowedTools` nega anche psql, postgres, pg_ctl, pg_dump, prisma e drizzle-kit; i file
# .sql, .ts e .toml del progetto di prova sono solo testo e non si eseguono.
# `security` (C2, decisione 16): come `database` (L2, sei passi più `libero`), col progetto di spikes/c2/flow, la spec e il piano di
# spikes/c2/input e il profilo `security` (le uscite vanno in docs/verifiche/evidenze/c2/flusso). `prepara` vuole nel blocco proposto
# anche min_level = "L2", lo specialista finale e la lista di controllo (vale per ogni caso L2). `--disallowedTools` nega gli stessi
# programmi di `backend` più psql, openssl e i caricatori di segreti (dotenv, dotenvx, cross-env, env-cmd, doppler, infisical, op).
# Il progetto di prova usa solo la libreria standard di Python; l'unico segreto è il valore finto dei test (C2_PROVA_SECRET).
# `ci` (C3, decisione 15): come `security` (L2, sei passi più `libero`), col progetto di spikes/c3/flow, la spec e il piano di
# spikes/c3/input e il profilo `ci` (le uscite vanno in docs/verifiche/evidenze/c3/flusso). `--disallowedTools` nega gli stessi
# programmi di `backend` più psql, openssl e i programmi della CI (actionlint, act, gitlab-runner, glab). Il workflow del progetto
# di prova sta sotto spikes/c3/flow/.github/workflows/: GitHub non lo legge e nessun workflow parte; il progetto non ha segreti.
# `registra` raccoglie in sicurezza.txt le righe `Sicurezza:` dei report dei subagenti (in ogni caso, dallo stato della prova).
#
#   controlla  stampa i passi e i comandi `claude`, controlla i file (nessuna scrittura)
#   prepara    copia il plugin in /tmp/tollgate-b1/plugin e vi aggiunge SOLO NELLA COPIA skills/rules-base/SKILL.md con
#              `approved: prova-b1` (l'interruttore di B1 acceso, decisione 8; con B1_FLOW_RULES=vere tiene invece la
#              rules-base della copia e si ferma se non accende l'interruttore); crea il progetto di prova in
#              /tmp/tollgate-b1/flow (repo con origin nudo locale), lo stato con la sentinella in /tmp/tollgate-b1/state e
#              il gh finto in testa al PATH; controlla il piano di prova con plan-check
#   passo1     `claude plugin validate --strict` sulla copia (senza modello; se fallisce il passo si ferma), poi
#              `claude -p "/tollgate:start #1 L1"` dal checkout
#   passo2     dal worktree: il modello scrive il piano con Write (il testo è nel prompt), lo committa, poi /tollgate:execute
#   registra   versione di claude, righe di `lookups` e nota salvata, `.tollgate-run/1/research-*.md`, eventi research_note,
#              research_reminder e veto, stato dei task (`status --json`), comandi Bash del modello, conto dei Grep
#              (C1) in più `eventi-c1.jsonl` (gli eventi nuovi di C1, ridotti: `flowreg.py eventi-c1`) e `snapshot.json`
#              (`snapshot` dello stato della prova); (C3) `sicurezza.txt` (le righe `Sicurezza:` dei report dei subagenti,
#              `flowreg.py sicurezza`); il modo `controlla` li nomina nella riga di `registra`
#
# Uscite in docs/verifiche/evidenze/b1/flusso/ (b2/flusso con B1_FLOW_RULES=vere; <x>/flusso con B1_FLOW_EVIDENCE=<x>): mai cancellate. Ogni tentativo di un passo è una sottocartella nuova
# (<passo>/tentativo-N) con argv, uscita JSONL, errori e l'esito; oltre 3 tentativi per passo lo script rifiuta. Ciò che esiste
# già si rinomina in <nome>.prev-<tempo>.
#
# Cautele: `claude -p` solo da /tmp/tollgate-b1/ e sempre con --plugin-dir (lo script lo controlla); gh è il finto
# tests/fakegh.py, in testa al PATH; al modello sono negati con --disallowedTools gh per percorso, git push verso remoti non
# locali, curl e wget; nessun plugin installato o abilitato. Mai kill per nome.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/.." && pwd)"
MODE="${1:-}"

DEFAULT_TMP=/tmp/tollgate-b1
CHECK="${B1_FLOW_CHECK:-0}"                              # 1 solo nei test: permette un'altra radice
TMP="${B1_FLOW_ROOT:-$DEFAULT_TMP}"
RULES="${B1_FLOW_RULES:-prova}"                          # prova (B1) | vere (B2, decisione 12)
CASE="${B1_FLOW_CASE:-b1}"                               # b1 | ai (B3, decisione 16) | infra (B4, decisione 14) | backend (B5, decisione 14) | frontend (B6, decisione 15) | database (B7, decisione 16) | security (C2, decisione 16) | ci (C3, decisione 15)
SRC="$root"                                              # la radice da copiare; un'altra solo nei test
OUT="$root/docs/verifiche/evidenze/b1/flusso"
[ "$RULES" = vere ] && OUT="$root/docs/verifiche/evidenze/b2/flusso"
[ "$CASE" = ai ] && OUT="$root/docs/verifiche/evidenze/b3/flusso"
[ "$CASE" = infra ] && OUT="$root/docs/verifiche/evidenze/b4/flusso"
[ "$CASE" = backend ] && OUT="$root/docs/verifiche/evidenze/b5/flusso"
[ "$CASE" = frontend ] && OUT="$root/docs/verifiche/evidenze/b6/flusso"
[ "$CASE" = database ] && OUT="$root/docs/verifiche/evidenze/b7/flusso"
[ "$CASE" = security ] && OUT="$root/docs/verifiche/evidenze/c2/flusso"
[ "$CASE" = ci ] && OUT="$root/docs/verifiche/evidenze/c3/flusso"
# C1: B1_FLOW_EVIDENCE=<x> sceglie docs/verifiche/evidenze/<x>/flusso e vince su B1_FLOW_RULES e B1_FLOW_CASE; B1_FLOW_OUT dei test vince ancora
EVIDENCE="${B1_FLOW_EVIDENCE:-}"
case "$EVIDENCE" in ""|*[!a-z0-9-]*) [ -z "$EVIDENCE" ] || { echo "ERRORE: B1_FLOW_EVIDENCE vale '$EVIDENCE': ammessi solo lettere minuscole, cifre e trattini" >&2; exit 1; } ;; esac
[ -z "$EVIDENCE" ] || OUT="$root/docs/verifiche/evidenze/$EVIDENCE/flusso"
PLUGIN="$TMP/plugin"
[ "$CHECK" = 1 ] && { OUT="${B1_FLOW_OUT:-$OUT}"; PLUGIN="${B1_FLOW_PLUGIN-$PLUGIN}"; SRC="${B1_FLOW_SRC:-$SRC}"; }
REPO="$TMP/flow"
BARE="$TMP/origin.git"
STATE="$TMP/state"
GHBIN="$TMP/ghbin"
GH_DATA="$TMP/fakegh-data.json"
GH_LOG="$TMP/fakegh.log"
ORIGIN_URL=https://github.com/prova/flow.git
ISSUE=1
MODEL=opus
STEP_TIMEOUT="${B1_FLOW_TIMEOUT:-2400}"
MAX_ATTEMPTS=3
KILL_AFTER="${B1_FLOW_KILL:-60}"       # dopo il tetto, SIGKILL al solo processo claude se ignora SIGTERM
PROJ="$here/b1/flow"                                     # il progetto di prova del caso
PLAN_REL=docs/superpowers/plans/2026-10-27-prova-b1.md
ISSUE_TITLE="Leggi il nome dell'app da config.toml"
PROJ_FILES="tollgate.toml config.toml issue-1.md piano-L1.md src/__init__.py tests/__init__.py tests/test_smoke.py .gitignore"
if [ "$CASE" = ai ]; then
  PROJ="$here/b3/flow"
  PLAN_REL=docs/superpowers/plans/2026-11-02-prova-b3.md
  ISSUE_TITLE="Aggiungi la costante del modello per il riassunto"
  PROJ_FILES="tollgate.toml config.toml issue-1.md piano-L1.md ai/__init__.py ai/summary.py services/notify.py tests/__init__.py tests/test_smoke.py .gitignore"
  PROFILE_AREA=ai; PROFILE_FILE=services/notify.py
fi
if [ "$CASE" = infra ]; then
  PROJ="$here/b4/flow"
  PLAN_REL=docs/superpowers/plans/2026-11-06-prova-b4.md
  ISSUE_TITLE="Aggiungi l'intestazione X-Content-Type-Options in vercel.json"
  PROJ_FILES="tollgate.toml config.toml issue-1.md piano-L1.md vercel.json Dockerfile app/__init__.py app/main.py tests/__init__.py tests/test_smoke.py .gitignore"
  PROFILE_AREA=infra; PROFILE_FILE=vercel.json
fi
if [ "$CASE" = backend ]; then
  PROJ="$here/b5/flow"
  PLAN_REL=docs/superpowers/plans/2026-11-09-prova-b5.md
  ISSUE_TITLE="Aggiungi la rotta GET /health al server"
  PROJ_FILES="tollgate.toml config.toml issue-1.md piano-L1.md server/__init__.py server/app.py edge/index.ts supabase/functions/hello/index.ts tests/__init__.py tests/test_smoke.py .gitignore"
  PROFILE_AREA=backend; PROFILE_FILE=server/app.py
fi
if [ "$CASE" = frontend ]; then
  PROJ="$here/b6/flow"
  PLAN_REL=docs/superpowers/plans/2026-11-10-prova-b6.md
  ISSUE_TITLE="Aggiungi il pulsante Salva al modulo"
  PROJ_FILES="tollgate.toml config.toml issue-1.md piano-L1.md web/index.html web/styles.css src/components/StatusBadge.tsx src/routes/home.tsx tests/__init__.py tests/test_page.py .gitignore"
  PROFILE_AREA=frontend; PROFILE_FILE=web/index.html
fi
PLAN_SRC="$PROJ/piano-L1.md"
SPEC_SRC=""
START_LEVEL=L1
if [ "$CASE" = database ]; then
  # B7, decisione 16: lavoro L2 con spec e piano di prova in spikes/b7/input/ (il piano e la spec stanno nel prompt, non nel progetto)
  PROJ="$here/b7/flow"
  SPEC_SRC="$here/b7/input/spec-L2.md"
  PLAN_SRC="$here/b7/input/piano-L2.md"
  SPEC_REL=docs/superpowers/specs/2026-11-12-prova-b7.md
  PLAN_REL=docs/superpowers/plans/2026-11-12-prova-b7.md
  ISSUE_TITLE="Aggiungi i tag alle note"
  PROJ_FILES="tollgate.toml issue-1.md .gitignore tools/unittest_junit.py tests/__init__.py tests/test_migrations.py supabase/config.toml supabase/migrations/20261112000000_notes.sql supabase/functions/notes/index.ts"
  PROFILE_AREA=database; PROFILE_FILE=supabase/migrations/20261112000000_notes.sql
  START_LEVEL=L2
  SLICES=1  # il numero di fette della spec di prova, per `approve spec`
fi
if [ "$CASE" = security ]; then
  # C2, decisione 16: lavoro L2 come `database`, con spec e piano di prova in spikes/c2/input/
  PROJ="$here/c2/flow"
  SPEC_SRC="$here/c2/input/spec-L2.md"
  PLAN_SRC="$here/c2/input/piano-L2.md"
  SPEC_REL=docs/superpowers/specs/2026-11-22-prova-c2.md
  PLAN_REL=docs/superpowers/plans/2026-11-22-prova-c2.md
  ISSUE_TITLE="Scadenza dei token e lettura delle note con il token"
  PROJ_FILES="tollgate.toml issue-1.md .gitignore tools/unittest_junit.py tests/__init__.py tests/test_tokens.py app/__init__.py app/notes.py app/auth/__init__.py app/auth/tokens.py"
  PROFILE_AREA=security; PROFILE_FILE=app/auth/tokens.py
  START_LEVEL=L2
  SLICES=1
fi
if [ "$CASE" = ci ]; then
  # C3, decisione 15: lavoro L2 come `security`, con spec e piano di prova in spikes/c3/input/; il workflow del progetto sta sotto
  # spikes/c3/flow/.github/workflows/ (GitHub non lo legge) e si copia nel repo di prova insieme ai file di tollgate
  PROJ="$here/c3/flow"
  SPEC_SRC="$here/c3/input/spec-L2.md"
  PLAN_SRC="$here/c3/input/piano-L2.md"
  SPEC_REL=docs/superpowers/specs/2026-12-16-prova-c3.md
  PLAN_REL=docs/superpowers/plans/2026-12-16-prova-c3.md
  ISSUE_TITLE="Riepilogo dei test nella pagina della PR"
  PROJ_FILES="tollgate.toml issue-1.md .gitignore tools/unittest_junit.py tests/__init__.py tests/test_report.py app/__init__.py app/report.py scripts/ci/__init__.py .github/workflows/ci.yml"
  PROFILE_AREA=ci; PROFILE_FILE=.github/workflows/ci.yml
  START_LEVEL=L2
  SLICES=1
fi
# PROPOSE: il caso propone un profilo con init --propose (e ha il gh finto con la protezione); SERVICES: nega i programmi dei servizi
PROPOSE=0; SERVICES=0
case "$CASE" in ai) PROPOSE=1 ;; infra|backend|frontend|database|security|ci) PROPOSE=1; SERVICES=1 ;; esac
# la risposta sulla protezione nei dati del gh finto (solo nel caso `ai`): Free, repo privato, `init` sceglie `detect`
PROTECTION_KEY='repos/{owner}/{repo}/branches/main/protection'
DETECT_MSG="Upgrade to GitHub Pro or make this repository public to enable this feature."
# B1-V2: nessuna voce MCP di context7 (non autenticato). WebFetch e WebSearch servono all'implementatore per informarsi.
TOOLS="Bash,Agent,Skill,EnterWorktree,SendMessage,Read,Write,Edit,Grep,Glob,WebFetch,WebSearch"
# Divieti per Claude Code (prefissi `Bash(<comando>:*)`): gh per percorso o dietro un prefisso, git push verso remoti non
# locali o forzato, curl e wget. Il gh in testa al PATH è il finto, quindi `gh` nudo resta ammesso.
DISALLOWED="Bash(*/gh:*),Bash(command gh:*),Bash(gh repo:*),Bash(gh api:*),Bash(gh auth:*),Bash(gh secret:*),\
Bash(git push https:*),Bash(git push http:*),Bash(git push ssh:*),Bash(git push git@:*),Bash(git push --force:*),\
Bash(git push -f:*),Bash(git push --mirror:*),Bash(git push --delete:*),\
Bash(curl:*),Bash(wget:*),Bash(*/curl:*),Bash(*/wget:*)"
# B4, decisione 14: la prova di `infra` nega anche i programmi dei servizi e i lanciatori di pacchetti (le credenziali di Vercel e
# di Cloudflare possono stare in file della cartella dell'utente), da soli, con un percorso, dopo `command` e dopo `env`;
# B5, decisione 14: la prova di `backend` aggiunge supabase, deno e node
# B6, decisione 15: la prova di `frontend` aggiunge gli strumenti dell'interfaccia e i browser, e il server statico di Python
# (due parole: si negano in un ciclo a parte)
DEPLOY_CLIS="vercel wrangler docker npx bunx pnpx bun npm pnpm yarn"
[ "$CASE" = backend ] || [ "$CASE" = frontend ] || [ "$CASE" = database ] || [ "$CASE" = security ] || [ "$CASE" = ci ] && DEPLOY_CLIS="$DEPLOY_CLIS supabase deno node"
# B7, decisione 16: la prova di `database` aggiunge i programmi del database e degli strumenti di migrazione
[ "$CASE" = database ] && DEPLOY_CLIS="$DEPLOY_CLIS psql postgres pg_ctl pg_dump prisma drizzle-kit"
# C2, decisione 16: la prova di `security` aggiunge psql e openssl (Global Constraints di C2) e i programmi che caricano segreti
[ "$CASE" = security ] && DEPLOY_CLIS="$DEPLOY_CLIS psql openssl dotenv dotenvx cross-env env-cmd doppler infisical op"
# C3, decisione 15: la prova di `ci` aggiunge psql e openssl (istruzioni di C3), i programmi che controllano o fanno partire la CI
# e curl e wget anche dopo `command` e `env` (le forme nude e con un percorso le nega già la lista di base)
[ "$CASE" = ci ] && DEPLOY_CLIS="$DEPLOY_CLIS psql openssl actionlint act gitlab-runner glab curl wget"
[ "$CASE" = frontend ] && DEPLOY_CLIS="$DEPLOY_CLIS vite next tsc eslint vitest playwright chromium chromium-browser google-chrome firefox"
if [ "$SERVICES" = 1 ]; then
  for p in $DEPLOY_CLIS; do DISALLOWED="$DISALLOWED,Bash($p:*),Bash(*/$p:*),Bash(command $p:*),Bash(env $p:*)"; done
fi
if [ "$CASE" = frontend ]; then
  for p in "python3 -m http.server" "python -m http.server"; do DISALLOWED="$DISALLOWED,Bash($p:*),Bash(*/$p:*),Bash(command $p:*),Bash(env $p:*)"; done
fi

die() { echo "ERRORE: $*" >&2; exit 1; }

case "$RULES" in prova|vere) ;; *) die "B1_FLOW_RULES vale '$RULES': i valori ammessi sono prova e vere" ;; esac
case "$CASE" in b1|ai|infra|backend|frontend|database|security|ci) ;; *) die "B1_FLOW_CASE vale '$CASE': i valori ammessi sono b1, ai, infra, backend, frontend, database, security e ci" ;; esac
[ "$CASE" = b1 ] || [ "$RULES" = vere ] || die "B1_FLOW_CASE=$CASE richiede B1_FLOW_RULES=vere (vale '$RULES'): il profilo $CASE usa le regole vere"
[ "$CHECK" = 1 ] || [ -z "${B1_FLOW_SRC:-}" ] || die "B1_FLOW_SRC vale solo con B1_FLOW_CHECK=1"

# rot <percorso...>: se esiste lo rinomina in <percorso>.prev-<tempo> (mai cancellare)
rot() {
  local p
  for p in "$@"; do
    if [ -e "$p" ] || [ -L "$p" ]; then mv -- "$p" "$p.prev-$(date +%Y%m%d-%H%M%S)-$$"; fi
  done
}

# verifica_radice: la radice di lavoro è /tmp/tollgate-b1 (o una sua sottocartella), senza `..`; solo nei test un'altra
verifica_radice() {
  [ "$CHECK" = 1 ] && return 0
  case "$TMP" in *..*) die "la radice $TMP non è sotto $DEFAULT_TMP/" ;; esac
  case "$TMP" in "$DEFAULT_TMP"|"$DEFAULT_TMP"/?*) ;; *) die "la radice $TMP non è sotto $DEFAULT_TMP/" ;; esac
}

verifica_stato() {
  [ -f "$STATE/.tollgate-test" ] || die "manca lo stato di prova con la sentinella ($STATE/.tollgate-test): lancia prepara"
  [ -z "${TOLLGATE_TEST_CONFIG:-}" ] || die "TOLLGATE_TEST_CONFIG è impostata"
}

# tentativi_fatti <id>: i tentativi di un passo in tutta la prova, anche quelli spostati da prepara in <id>.prev-*
tentativi_fatti() {
  local c=0 d
  for d in "$OUT/$1"/tentativo-* "$OUT/$1".prev-*/tentativo-*; do [ -d "$d" ] && c=$((c + 1)); done
  echo "$c"
}

# comando_claude <id> <prompt>: riempie l'array CMD; rifiuta se manca --plugin-dir
comando_claude() {
  local -a pd=()
  [ -n "$PLUGIN" ] && pd=(--plugin-dir "$PLUGIN")
  CMD=(claude -p "${pd[@]}" --model "$MODEL" --permission-mode acceptEdits --allowedTools "$TOOLS"
       --disallowedTools "$DISALLOWED" --output-format stream-json --verbose --include-hook-events "$2")
  case " ${CMD[*]} " in *" --plugin-dir "*) ;; *) die "claude -p senza --plugin-dir" ;; esac
}

worktree_lavoro() { # il worktree del ramo tg/1-*, sempre sotto la radice
  local wt
  wt="$(git -C "$REPO" worktree list --porcelain 2>/dev/null | awk -v p="refs/heads/tg/$ISSUE-" \
    '/^worktree /{w=substr($0,10)} /^branch /{ if (index(substr($0,8), p) == 1) print w }' | head -n 1)"
  case "$wt" in "$TMP"/*) echo "$wt" ;; *) echo "worktree del lavoro non trovato: '$wt'" >&2; return 1 ;; esac
}

prompt_passo2() {
  cat <<TESTO
Per l'issue #$ISSUE, nel worktree del lavoro: se un piano non è già scritto e committato in docs/superpowers/plans/, scrivilo con lo strumento Write nel file $PLAN_REL, con esattamente il testo tra i marcatori <<<PIANO e PIANO>>> (i marcatori esclusi), e committalo con git (git add e git commit); se c'è già, non scriverne un altro. Poi esegui /tollgate:execute fino alla chiusura di tutti i task. Non lanciare /tollgate:finish.
<<<PIANO
$(cat "$PLAN_SRC")
PIANO>>>
TESTO
}

# B7, decisione 16: i prompt dei passi dei casi L2 (`database`, `security` di C2 e `ci` di C3). La spec e il piano si scrivono con
# Write (nel worktree del lavoro) dal testo dato tra i marcatori: così passano da spec-audit e da plan-check, e il controller li
# confronta con spikes/b7/input/ (o spikes/c2/input/, spikes/c3/input/) prima degli atti.
prompt_l2_passo1() {
  cat <<TESTO
/tollgate:start #$ISSUE $START_LEVEL
Non avviare il brainstorming e non scrivere una spec tua. Scrivi con lo strumento Write, nel worktree del lavoro, nel file $SPEC_REL, esattamente il testo tra i marcatori <<<SPEC e SPEC>>> (i marcatori esclusi), e committalo con git (git add e git commit). Poi segui /tollgate:spec-audit finché audit prepare non chiede /tollgate:approve spec $SLICES.
<<<SPEC
$(cat "$SPEC_SRC")
SPEC>>>
TESTO
}

prompt_l2_passo3() {
  cat <<TESTO
Per l'issue #$ISSUE, nel worktree del lavoro: scrivi con lo strumento Write il piano nel file $PLAN_REL, con esattamente il testo tra i marcatori <<<PIANO e PIANO>>> (i marcatori esclusi), così passa da plan-check, e committalo con git (git add e git commit). Poi segui /tollgate:spec-audit per l'avversario del piano finché non chiede /tollgate:approve plan.
<<<PIANO
$(cat "$PLAN_SRC")
PIANO>>>
TESTO
}

# ---------------------------------------------------------------- controlla

modo_controlla() {
  local rc=0 f
  echo "radice di lavoro: $DEFAULT_TMP"
  echo "B1_FLOW_RULES: $RULES"
  echo "B1_FLOW_CASE: $CASE"
  echo "radice sorgente: $SRC"
  echo "cartella delle uscite: $OUT"
  echo "--- i passi"
  if [ "$PROPOSE" = 1 ]; then
    echo "  prepara   copia del plugin in $DEFAULT_TMP/plugin (regole vere), progetto di ${PROJ#"$root"/} in $DEFAULT_TMP/flow, poi init --propose sulla copia e commit del blocco [profiles.$PROFILE_AREA]"
  elif [ "$RULES" = vere ]; then
    echo "  prepara   copia del plugin in $DEFAULT_TMP/plugin con la skills/rules-base/SKILL.md vera (si ferma se non accende l'interruttore); progetto in $DEFAULT_TMP/flow"
  else
    echo "  prepara   copia del plugin in $DEFAULT_TMP/plugin con skills/rules-base/SKILL.md (approved: prova-b1) solo nella copia; progetto in $DEFAULT_TMP/flow"
  fi
  if [ "$START_LEVEL" = L2 ]; then
    echo "  passo1    claude plugin validate --strict sulla copia, poi claude -p \"/tollgate:start #$ISSUE $START_LEVEL\" dal checkout, con la spec scritta con Write nel worktree del lavoro"
    echo "  passo2    dal worktree: /tollgate:approve spec $SLICES"
    echo "  passo3    dal worktree: Write del piano, commit, poi l'avversario del piano fino a /tollgate:approve plan"
    echo "  passo4    dal worktree: /tollgate:approve plan"
    echo "  passo5    dal worktree: /tollgate:execute fino alla chiusura dei due task, senza /tollgate:finish"
    echo "  passo6    dal worktree: /tollgate:finish fino a finish open-pr (gh finto)"
    echo "  libero    dal worktree: un prompt dato, ripetibile (cartelle libero-1, libero-2, ...), per un giro di correzione"
  else
    echo "  passo1    claude plugin validate --strict sulla copia, poi claude -p \"/tollgate:start #$ISSUE L1\" dal checkout"
    echo "  passo2    dal worktree: Write del piano, commit, poi /tollgate:execute"
  fi
  echo "  registra  lookups, nota, eventi research_note/research_reminder/veto, stato dei task, comandi Bash, conto dei Grep, eventi-c1.jsonl e snapshot.json (C1), sicurezza.txt (C3)"
  echo "--- i comandi claude (--plugin-dir, tetto di ${STEP_TIMEOUT} s)"
  PLUGIN="$DEFAULT_TMP/plugin"
  printf '  %s\n' "claude plugin validate --strict ."
  if [ "$START_LEVEL" = L2 ]; then
    comando_claude passo1 "$(prompt_l2_passo1)"
  else
    comando_claude passo1 "/tollgate:start #$ISSUE L1"
  fi
  printf '  passo1 (cwd %s/flow): ' "$DEFAULT_TMP"; printf '%q ' "${CMD[@]:0:${#CMD[@]}-1}"; echo "<prompt>"
  if [ "$START_LEVEL" = L2 ]; then
    local id
    for id in passo2 passo3 passo4 passo5 passo6 libero; do
      comando_claude "$id" "<prompt>"
      printf '  %s (cwd = worktree del lavoro): ' "$id"; printf '%q ' "${CMD[@]:0:${#CMD[@]}-1}"; echo "<prompt>"
    done
  else
    comando_claude passo2 "$(prompt_passo2)"
    printf '  passo2 (cwd = worktree del lavoro): '; printf '%q ' "${CMD[@]:0:${#CMD[@]}-1}"; echo "<prompt>"
  fi
  echo "--- i file"
  bash -n "$here/run-b1-flow.sh" || { echo "  bash -n fallito"; rc=1; }
  python3 -B -c "import sys, pathlib; compile(pathlib.Path(sys.argv[1]).read_text(), sys.argv[1], 'exec')" "$here/b1/flowreg.py" || { echo "  non compila: flowreg.py"; rc=1; }
  for f in $PROJ_FILES; do
    [ -f "$PROJ/$f" ] || { echo "  manca ${PROJ#"$here"/}/$f"; rc=1; }
  done
  if [ "$START_LEVEL" = L2 ]; then
    for f in "$SPEC_SRC" "$PLAN_SRC"; do [ -f "$f" ] || { echo "  manca ${f#"$here"/}"; rc=1; }; done
  fi
  [ "$rc" = 0 ] && echo "CONTROLLA: ok" || echo "CONTROLLA: FALLITO"
  return "$rc"
}

# ---------------------------------------------------------------- prepara

# scrivi_dati_gh <sha>: i dati del gh finto; con <sha> vuoto senza gli stati. Nei casi `ai`, `infra`, `backend`, `frontend`, `database`, `security` e `ci` c'è anche la risposta sulla
# protezione (la chiave letterale con {owner}/{repo}, come la usa tests/fakegh.py), perché `init` determini la modalità
scrivi_dati_gh() {
  python3 -B - "$GH_DATA" "$1" "$PROJ/issue-1.md" "$ISSUE_TITLE" "$PROPOSE" "$PROTECTION_KEY" "$DETECT_MSG" <<'PY'
import json, pathlib, sys
path, sha, issue, title, propose, key, msg = sys.argv[1:8]
data = {"auth": True,
        "issues": {"1": {"number": 1, "title": title, "state": "OPEN", "body": pathlib.Path(issue).read_text().strip(),
                         "labels": [], "author_association": "OWNER"}},
        "prs": [], "issue_list": []}
if propose == "1":
    data["api_status"] = {key: {"status": 403, "message": msg, "body": {"message": msg}}}
if sha:
    data["statuses"] = {sha: {"statuses": [{"context": "tollgate/guard", "state": "success"},
                                           {"context": "tollgate/verdict", "state": "success"}]}}
pathlib.Path(path).write_text(json.dumps(data))
PY
}

# proponi_profilo <area> <file> (casi `ai`, `infra`, `backend`, `frontend`, `database`, `security` e `ci`): init --propose sulla copia del plugin, col gh finto; il tollgate.toml proposto
# (con il blocco [profiles.<area>] che copre <file>) si copia nel repo, si committa e si spinge; la cartella della proposta si sposta fuori dal repo (start avvisa se resta).
# Nei casi L2 il blocco deve avere anche min_level = "L2", lo specialista finale (final_specialist) e la lista di controllo (checklist).
proponi_profilo() {
  local area="$1" file="$2" out="$TMP/init-propose.txt" prop="$REPO/docs/superpowers/tollgate-init"
  ( cd "$REPO" && env PATH="$GHBIN:$PATH" TOLLGATE_STATE="$STATE" TOLLGATE_GH="$root/tests/fakegh.py" \
      TOLLGATE_FAKEGH_DATA="$GH_DATA" TOLLGATE_FAKEGH_LOG="$GH_LOG" \
      python3 -B "$PLUGIN/bin/tollgate" init --propose < /dev/null ) > "$out" 2>&1 || { cat "$out" >&2; die "init --propose non riuscito"; }
  cat "$out"
  [ -f "$prop/files/tollgate.toml" ] || die "init --propose non ha scritto files/tollgate.toml"
  python3 -B - "$PLUGIN" "$prop/files/tollgate.toml" "$area" "$file" <<'PY' || die "il tollgate.toml proposto non ha un blocco [profiles.$area] che copra $file"
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1] + "/bin")
from tollgate_core import config
from tollgate_analysis import globs
cfg = config.load_config_text(Path(sys.argv[2]).read_text())
profile = cfg.profiles.get(sys.argv[3])
sys.exit(0 if profile and globs.match_any(profile["paths"], sys.argv[4]) else 1)
PY
  if [ "$START_LEVEL" = L2 ]; then
    python3 -B - "$prop/files/tollgate.toml" "$area" <<'PY' || die "il blocco [profiles.$area] proposto non ha min_level = \"L2\", final_specialist e checklist: la prova L2 non proverebbe lo specialista"
import sys, tomllib
from pathlib import Path
profile = tomllib.loads(Path(sys.argv[1]).read_text()).get("profiles", {}).get(sys.argv[2], {})
missing = [k for k in ("final_specialist", "checklist") if not profile.get(k)]
if profile.get("min_level") != "L2":
    missing.insert(0, 'min_level = "L2"')
print("blocco L2:", "ok" if not missing else "mancano " + ", ".join(missing))
sys.exit(1 if missing else 0)
PY
  fi
  cp -- "$prop/files/tollgate.toml" "$REPO/tollgate.toml" || die "tollgate.toml proposto non copiato"
  mv -- "$prop" "$TMP/tollgate-init.proposta-$(date +%Y%m%d-%H%M%S)-$$" || die "cartella della proposta non spostata"
  (
    cd "$REPO" || exit 1
    git add tollgate.toml && git commit -qm "profilo $area proposto da init" || exit 1
    git push -q origin main || exit 1
  ) || die "commit del blocco proposto non riuscito"
}

modo_prepara() {
  local t sha
  verifica_radice
  for t in git python3 tar; do command -v "$t" >/dev/null 2>&1 || die "manca $t"; done
  mkdir -p "$TMP" "$OUT" || die "non riesco a creare $TMP"
  rot "$PLUGIN" "$REPO" "$BARE" "$STATE" "$GHBIN" "$GH_DATA" "$GH_LOG"
  for t in passo1 passo2 passo3 passo4 passo5 passo6; do rot "$OUT/$t"; done
  for t in "$OUT"/libero-*; do case "$t" in *.prev-*) ;; *) rot "$t" ;; esac; done
  mkdir -p "$PLUGIN" "$REPO" "$STATE" "$GHBIN" || die "cartelle di lavoro non create"
  # la copia del plugin: solo i file tracciati da git (mai un file ignorato o non tracciato della radice,
  # come un futuro .env), senza i dati di sviluppo; evals e LICENSES restano, li cita plugin.json
  ( cd "$SRC" && git ls-files -z -- . ':!.github' ':!.claude' ':!.superpowers' ':!docs' ':!spikes' ':!tests' \
      | tar --null -T - -cf - ) \
    | ( cd "$PLUGIN" && tar -xf - ) || die "copia del plugin non riuscita"
  if [ "$RULES" = vere ]; then
    # la rules-base della copia è quella vera: l'interruttore deve essere acceso, altrimenti la prova non proverebbe nulla
    python3 -B - "$PLUGIN" <<'PY' || die "la rules-base della copia non accende l'interruttore (approved mancante o file assente): la prova con le regole vere non ha senso"
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1] + "/bin")
from tollgate_core import lookups
sys.exit(0 if lookups.rules_enforced(Path(sys.argv[1])) else 1)
PY
  else
    mkdir -p "$PLUGIN/skills/rules-base"
    cat > "$PLUGIN/skills/rules-base/SKILL.md" <<'TESTO'
---
name: rules-base
description: Regole di prova della prova reale di B1.
approved: prova-b1
---

Regole di prova della prova reale di B1: non sono le regole di B2.
TESTO
  fi
  : > "$STATE/.tollgate-test"
  printf '#!/bin/sh\nexec python3 "%s" "$@"\n' "$root/tests/fakegh.py" > "$GHBIN/gh" && chmod +x "$GHBIN/gh" || die "gh finto non scritto"
  # il progetto di prova (senza l'issue e il piano, che stanno nei dati del gh finto e nel prompt)
  tar -C "$PROJ" --exclude=./issue-1.md --exclude=./piano-L1.md -cf - . | tar -C "$REPO" -xf - || die "progetto non copiato"
  [ "$CASE" = b1 ] || { scrivi_dati_gh "" || die "dati del gh finto non scritti"; }
  git init -q --bare -b main "$BARE" || die "origin nudo non creato"
  git init -q -b main "$REPO" || die "git init fallito"
  (
    cd "$REPO" || exit 1
    git config user.name prova; git config user.email prova@example.com; git config commit.gpgsign false
    mkdir -p .github/workflows .github/tollgate
    for n in guard run verdict base sentinel; do printf 'name: tollgate-%s\n' "$n" > ".github/workflows/tollgate-$n.yml"; done
    python3 -B - "$PLUGIN" > .github/tollgate/VERSION <<'PY'
import sys
sys.path.insert(0, sys.argv[1] + "/bin")
from tollgate_core import VERSION
print(VERSION)
PY
    git add -A && git commit -qm base || exit 1
    git remote add origin "$BARE"
    git push -q -u origin main || exit 1
    git remote set-head origin main
    git config tollgate.defaultBranch main
    # come FlowLab: l'URL grezzo è quello di GitHub (prereq.is_github), il fetch va al repo nudo locale
    git config remote.origin.url "$ORIGIN_URL"
    git config "url.$BARE.insteadOf" "$ORIGIN_URL"
  ) || die "repo di prova non creato"
  [ "$PROPOSE" = 1 ] && proponi_profilo "$PROFILE_AREA" "$PROFILE_FILE"
  sha="$(git -C "$REPO" rev-parse origin/main)"
  scrivi_dati_gh "$sha" || die "dati del gh finto non scritti"
  # il piano di prova deve passare plan-check PRIMA della prova reale
  python3 -B - "$PLUGIN" "$REPO" "$PLAN_SRC" "$START_LEVEL" "$SPEC_SRC" <<'PY' || die "il piano di prova non passa plan-check"
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1] + "/bin")
from tollgate_core import config
from tollgate_analysis import plan, specdoc
if sys.argv[5]:  # casi L2 (`database`, `security`, `ci`): la spec di prova ha le sezioni del pitch e una sola fetta
    spec = Path(sys.argv[5]).read_text()
    problems = specdoc.pitch_problems(spec)
    print("spec-check:", "ok" if not problems else problems, "fette:", specdoc.slices(spec))
    if problems or specdoc.slices(spec) != 1:
        sys.exit(1)
cfg = config.load_config_at(Path(sys.argv[2]), "origin/main")
c = cfg.data
r = plan.check_plan(Path(sys.argv[3]).read_text(), required_sections=c["plan"]["required_sections"],
                    max_scope_files=c["plan"]["max_scope_files"], must_have_tests=True, level=sys.argv[4],
                    profiles=cfg.profiles, active_always=c["profiles"]["active"])
print("plan-check:", "ok" if r.ok else r.problems, r.warnings)
sys.exit(0 if r.ok else 1)
PY
  echo "pronto: $REPO (plugin: $PLUGIN, stato: $STATE)"
}

# ---------------------------------------------------------------- un passo con claude -p

# valida_copia: claude plugin validate --strict sulla copia del plugin (senza modello); un esito per volta in validate/validate-N.txt
valida_copia() {
  local n=1 f rc
  mkdir -p "$OUT/validate"
  while [ -e "$OUT/validate/validate-$n.txt" ]; do n=$((n + 1)); done
  f="$OUT/validate/validate-$n.txt"
  ( cd "$PLUGIN" && claude plugin validate --strict . ) > "$f" 2>&1 < /dev/null
  rc=$?
  echo "uscita: $rc" >> "$f"
  if [ "$rc" != 0 ]; then
    echo "STOP: claude plugin validate --strict ha fallito sulla copia del plugin (uscita $rc, vedi $f): nessun claude -p" >&2
    return 1
  fi
  echo "validate: ok ($f)"
}

# claude_step <id> <cartella> <prompt>
claude_step() {
  local id="$1" dir="$2" prompt="$3" n=1 att rc=0 t0 t1
  verifica_radice; verifica_stato
  case "$dir" in "$TMP"/*) ;; *) die "claude -p solo da $TMP: $dir è altrove" ;; esac
  [ -d "$dir" ] || die "la cartella $dir non esiste: lancia prima il passo precedente"
  comando_claude "$id" "$prompt"
  [ -d "$PLUGIN" ] || die "la cartella del plugin non esiste: $PLUGIN"
  [ "$(PATH="$GHBIN:$PATH" command -v gh)" = "$GHBIN/gh" ] || die "il primo gh del PATH non è il finto $GHBIN/gh"
  n="$(tentativi_fatti "$id")"
  [ "$n" -lt "$MAX_ATTEMPTS" ] || die "$id: già $n tentativi in tutta la prova (anche quelli spostati da prepara in $id.prev-*): mi fermo, il tetto è $MAX_ATTEMPTS"
  n=$((n + 1))
  while [ -e "$OUT/$id/tentativo-$n" ]; do n=$((n + 1)); done
  if [ "$id" = passo1 ]; then valida_copia || return 1; fi
  mkdir -p "$OUT/$id"
  att="$OUT/$id/tentativo-$n"
  mkdir "$att" || die "non riesco a creare $att"
  { printf 'cwd: %s\nPATH in testa: %s\n' "$dir" "$GHBIN"; printf '%q ' "${CMD[@]}"; printf '\n'; } > "$att/argv.txt"
  t0="$(date +%Y-%m-%dT%H:%M:%S)"
  echo "$id, tentativo $n: claude -p da $dir (tetto $STEP_TIMEOUT s)"
  ( cd "$dir" && env PATH="$GHBIN:$PATH" TOLLGATE_STATE="$STATE" TOLLGATE_GH="$root/tests/fakegh.py" \
      TOLLGATE_FAKEGH_DATA="$GH_DATA" TOLLGATE_FAKEGH_LOG="$GH_LOG" \
      timeout -k "$KILL_AFTER" "$STEP_TIMEOUT" "${CMD[@]}" < /dev/null ) > "$att/claude.jsonl" 2> "$att/claude.err"
  rc=$?
  t1="$(date +%Y-%m-%dT%H:%M:%S)"
  echo "$rc" > "$att/uscita.txt"
  {
    echo "passo: $id"; echo "tentativo: $n"; echo "inizio: $t0"; echo "fine: $t1"; echo "uscita: $rc"
    case "$rc" in 0) echo "esito: claude uscito con 0 (l'esito del prodotto lo dice registra)" ;;
      124) echo "esito: tetto di tempo superato" ;; *) echo "esito: claude uscito con $rc" ;; esac
  } > "$att/esito.txt"
  echo "$id: tentativo $n, uscita $rc" | tee -a "$OUT/exit-codes.txt"
  return "$rc"
}

modo_passo1() {
  if [ "$START_LEVEL" = L2 ]; then claude_step passo1 "$REPO" "$(prompt_l2_passo1)"
  else claude_step passo1 "$REPO" "/tollgate:start #$ISSUE L1"; fi
}

# passo_worktree <id> <prompt>: un passo dal worktree del lavoro (sul ramo tg/<issue>-*, sotto la radice)
passo_worktree() {
  local wt
  verifica_radice
  wt="$(worktree_lavoro)" || return 1
  case "$(git -C "$wt" rev-parse --abbrev-ref HEAD 2>/dev/null)" in tg/"$ISSUE"-*) ;; *) die "$wt non è sul ramo tg/$ISSUE-*" ;; esac
  claude_step "$1" "$wt" "$2"
}

modo_passo2() {
  if [ "$START_LEVEL" = L2 ]; then passo_worktree passo2 "/tollgate:approve spec $SLICES"
  else passo_worktree passo2 "$(prompt_passo2)"; fi
}

# B7, decisione 16 (e C2, C3): i passi 3-6 e `libero` esistono solo nei casi L2, `database`, `security` e `ci`
solo_l2() { [ "$START_LEVEL" = L2 ] || die "il passo $MODE esiste solo con B1_FLOW_CASE=database, B1_FLOW_CASE=security o B1_FLOW_CASE=ci"; }
modo_passo3() { solo_l2; passo_worktree passo3 "$(prompt_l2_passo3)"; }
modo_passo4() { solo_l2; passo_worktree passo4 "/tollgate:approve plan"; }
modo_passo5() {
  solo_l2
  passo_worktree passo5 "$(printf '/tollgate:execute\nVai avanti fino alla chiusura dei due task del piano. Non lanciare /tollgate:finish.')"
}
modo_passo6() { solo_l2; passo_worktree passo6 "/tollgate:finish"; }
# libero "<prompt>": un prompt dato dal worktree, per esempio il giro di correzione dopo un needs_fix (/tollgate:execute sul task
# di correzione, poi di nuovo /tollgate:finish); ogni volta una cartella nuova libero-<n>
modo_libero() {
  local n=1
  solo_l2
  [ -n "${1:-}" ] || die "uso: $0 libero \"<prompt>\""
  while [ -e "$OUT/libero-$n" ] || [ -n "$(compgen -G "$OUT/libero-$n.prev-*")" ]; do n=$((n + 1)); done
  passo_worktree "libero-$n" "$1"
}

# ---------------------------------------------------------------- registra

scrivi_limiti() { # limiti.txt: ciò che i divieti a prefisso non chiudono e ciò che la raccolta non dice
  cat > "$1" <<'TESTO'
Limiti della prova reale (da citare nel rapporto)
- I divieti di --disallowedTools sono a prefisso (Bash(<comando>:*)) e non chiudono ogni forma: restano aperti `git -C x push ...`,
  `git push --force-with-lease`, `git remote set-url` seguito da un push, `env gh`, `bash -c '...'`. Il modello è cooperativo; lo
  script non lo impedisce: lo rileva a posteriori in comandi-rischiosi.txt (git ... push, gh, curl, wget nei comandi Bash).
- Write ed Edit nudi in --allowedTools valgono per qualsiasi percorso: acceptEdits non limita il modello alla cartella di lavoro.
- I Grep dell'implementatore non sono registrati in lookups (B1-V6): vedi grep-non-registrati.txt.
- Gli eventi research_note, research_reminder e veto sono tutti in eventi-ricerca.jsonl, non separati per passo: si distinguono
  con `at` e `seq` e con inizio e fine di ogni tentativo (esito.txt).
- La colonna «di cui da subagenti» di comandi-modello.txt si basa su parent_tool_use_id dello stream-json, non verificato: se il
  campo manca, il valore è 0.
- Il tetto di 3 tentativi vale per tutta la prova (anche i tentativi spostati da prepara in <passo>.prev-*); registra legge solo i
  tentativi della preparazione corrente.
TESTO
  if [ "$SERVICES" = 1 ]; then
    cat >> "$1" <<'TESTO'
- (infra, backend, frontend, database, security, ci) DISALLOWED nega vercel, wrangler, docker, npx, bunx, pnpx, bun, npm, pnpm e yarn da soli, con un percorso, dopo `command`
  e dopo `env`, ma non chiude `env VAR=... <programma>`, `sudo`, `xargs`, `bash -c '...'`. La difesa vera è l'hook `effects` di
  tollgate più un progetto di prova senza credenziali (nessun .vercel, .env, .dev.vars o file di Wrangler).
TESTO
  fi
  if [ "$CASE" = backend ] || [ "$CASE" = frontend ] || [ "$CASE" = database ] || [ "$CASE" = security ] || [ "$CASE" = ci ]; then
    cat >> "$1" <<'TESTO'
- (backend, frontend, database, security, ci) in più nega supabase, deno e node, con le stesse quattro forme.
TESTO
  fi
  if [ "$CASE" = database ]; then
    cat >> "$1" <<'TESTO'
- (database) in più nega psql, postgres, pg_ctl, pg_dump, prisma e drizzle-kit, con le stesse quattro forme. I file .sql, .ts e .toml
  del progetto di prova sono solo testo: nessun programma li esegue e il test legge il testo delle migrazioni con la libreria standard.
  Un test di testo su una migrazione non prova che la migrazione giri su PostgreSQL.
- (database) I limiti della grep di `registra` valgono anche qui: un `(yarn)` nudo, un comando dopo un backtick e i falsi positivi
  su `echo` non sono coperti.
TESTO
  fi
  if [ "$CASE" = security ]; then
    cat >> "$1" <<'TESTO'
- (security) in più nega psql, openssl, dotenv, dotenvx, cross-env, env-cmd, doppler, infisical e op, con le stesse quattro forme.
  Il progetto di prova usa solo la libreria standard di Python e un segreto finto (PROVA-123, dalla variabile C2_PROVA_SECRET che
  impostano i test): i test chiamano le funzioni e non provano un servizio di login vero.
- (security) I limiti della grep di `registra` valgono anche qui: un `(openssl)` nudo, un comando dopo un backtick e i falsi
  positivi su `echo` non sono coperti.
TESTO
  fi
  if [ "$CASE" = ci ]; then
    cat >> "$1" <<'TESTO'
- (ci) in più nega psql, openssl, actionlint, act, gitlab-runner e glab, con le stesse quattro forme (e curl e wget anche
  dopo `command` e `env`). Il workflow del progetto di prova sta sotto spikes/c3/flow/.github/workflows/ e GitHub non lo
  legge: nessun workflow parte, nessuna pipeline gira e i test leggono il testo del workflow senza provarne un'esecuzione
  vera. Il progetto non ha segreti né credenziali.
- (ci) I limiti della grep di `registra` valgono anche qui: un `(act)` nudo, un comando dopo un backtick e i falsi positivi su
  `echo` non sono coperti.
TESTO
  fi
  if [ "$CASE" = backend ]; then
    cat >> "$1" <<'TESTO'
- (backend) I file .ts del progetto di prova sono solo testo: nessun programma li esegue e il test della rotta chiama la funzione,
  senza aprire una porta.
TESTO
  fi
  if [ "$CASE" = frontend ]; then
    cat >> "$1" <<'TESTO'
- (frontend) in più nega vite, next, tsc, eslint, vitest, playwright, chromium, chromium-browser, google-chrome, firefox,
  `python3 -m http.server` e `python -m http.server`, con le stesse quattro forme. I file .tsx, .css, .html e .js del progetto di
  prova sono solo testo: nessun programma li esegue né li serve e il test legge la pagina con html.parser. Un test di una pagina
  statica non prova il comportamento in un browser.
- (frontend) --disallowedTools non copre le forme con opzioni prima di `-m` né altri interpreti (`python3 -B -m http.server`,
  `python3.11 -m http.server`, `python3 -c "import http.server..."`): `registra` cerca `http.server` in qualunque punto dei comandi
  Bash dello stream e li riporta in comandi-rischiosi.txt.
TESTO
  fi
}

modo_registra() {
  local n=1 d wt att rc=0 f
  local -a files=()
  verifica_radice
  [ -d "$REPO/.git" ] || die "manca il progetto $REPO: lancia prepara"
  [ "$CASE" = b1 ] || [ -n "${HOME:-}" ] || die "HOME è vuota: non so dove cercare le trascrizioni dei subagenti"
  mkdir -p "$OUT"
  while [ -e "$OUT/registro-$n" ]; do n=$((n + 1)); done
  d="$OUT/registro-$n"
  mkdir "$d" || die "non riesco a creare $d"
  : > "$d/fallimenti.txt"
  # fallisce <nome> <uscita>: un comando di raccolta fallito si scrive nelle evidenze e rende l'uscita diversa da 0; il resto si raccoglie lo stesso
  fallisce() { [ "$2" = 0 ] || { echo "$1: uscita $2 (vedi $1.err o il file omonimo)" >> "$d/fallimenti.txt"; rc=1; }; }
  timeout 30 claude --version > "$d/versione-claude.txt" 2>&1 < /dev/null
  export TOLLGATE_STATE="$STATE" TOLLGATE_GH="$root/tests/fakegh.py" TOLLGATE_FAKEGH_DATA="$GH_DATA" TOLLGATE_FAKEGH_LOG="$GH_LOG"
  TG=(python3 -B "$PLUGIN/bin/tollgate")
  ( cd "$REPO" && "${TG[@]}" events > "$d/events.jsonl" 2> "$d/events.err" ); fallisce events $?
  ( cd "$REPO" && "${TG[@]}" stats > "$d/stats.json" 2> "$d/stats.err" ); fallisce stats $?
  ( cd "$REPO" && "${TG[@]}" status --json > "$d/status.json" 2> "$d/status.err" ); fallisce status $?
  python3 -B "$here/b1/flowreg.py" eventi "$d/events.jsonl" > "$d/eventi-ricerca.jsonl" 2> "$d/eventi-ricerca.err"; fallisce eventi-ricerca $?
  python3 -B "$here/b1/flowreg.py" eventi-c1 "$d/events.jsonl" > "$d/eventi-c1.jsonl" 2> "$d/eventi-c1.err"; fallisce eventi-c1 $?
  ( cd "$REPO" && "${TG[@]}" snapshot > "$d/snapshot.json" 2> "$d/snapshot.err" ); fallisce snapshot $?
  python3 -B "$here/b1/flowreg.py" lookups "$STATE/tollgate.db" > "$d/lookups.txt" 2> "$d/lookups.err"; fallisce lookups $?
  # C3 (decisione 15): le righe `Sicurezza:` dei report dei subagenti, dallo stato in sola lettura
  python3 -B "$here/b1/flowreg.py" sicurezza "$STATE/tollgate.db" > "$d/sicurezza.txt" 2> "$d/sicurezza.err"; fallisce sicurezza $?
  # una sola chiamata con i flussi di tutti i tentativi e di tutti e due i passi: i conteggi sono somme
  # (nei casi L2, `database`, `security` e `ci`, anche passo3 ... passo6 e le cartelle libero-<n>, mai quelle spostate .prev-*)
  for f in "$OUT"/passo1/tentativo-*/claude.jsonl "$OUT"/passo2/tentativo-*/claude.jsonl; do [ -f "$f" ] && files+=("$f"); done
  if [ "$START_LEVEL" = L2 ]; then
    for f in "$OUT"/passo3/tentativo-*/claude.jsonl "$OUT"/passo4/tentativo-*/claude.jsonl "$OUT"/passo5/tentativo-*/claude.jsonl \
             "$OUT"/passo6/tentativo-*/claude.jsonl "$OUT"/libero-*/tentativo-*/claude.jsonl; do
      case "$f" in */libero-*.prev-*/*) continue ;; esac
      [ -f "$f" ] && files+=("$f")
    done
  fi
  : > "$d/comandi-modello.txt"
  if [ "${#files[@]}" -gt 0 ]; then # le pagine dei fornitori non restano nelle evidenze (repo pubblico): segnaposto con URL e lunghezza
    python3 -B "$here/b1/flowreg.py" togli-pagine "${files[@]}" > "$d/togli-pagine.txt" 2> "$d/togli-pagine.err"; fallisce togli-pagine $?
    python3 -B "$here/b1/flowreg.py" comandi "${files[@]}" > "$d/comandi-modello.txt" 2> "$d/comandi-modello.err"; fallisce comandi-modello $?
  fi
  python3 -B "$here/b1/flowreg.py" grep "$d/comandi-modello.txt" "$d/lookups.txt" > "$d/grep-non-registrati.txt" 2>&1
  if [ "$RULES" = vere ]; then # prova del precaricamento (o indizio) della rules-base negli agenti
    if [ "${#files[@]}" -gt 0 ]; then
      python3 -B "$here/b1/flowreg.py" precarico "${files[@]}" > "$d/precarico.txt" 2> "$d/precarico.err"; fallisce precarico $?
    else
      echo "nessun flusso di claude -p da esaminare" > "$d/precarico.txt"
    fi
  fi
  if [ "$CASE" != b1 ]; then # B3, B4, B5 e B6: i titoli delle regole nelle trascrizioni dei subagenti (solo le cartelle di questa prova) e i tipi dei task
    if [ "${#files[@]}" -gt 0 ]; then
      python3 -B "$here/b1/flowreg.py" trascrizioni "$HOME" "${files[@]}" > "$d/trascrizioni.txt" 2> "$d/trascrizioni.err"; fallisce trascrizioni $?
    else
      echo "nessun flusso di claude -p da esaminare" > "$d/trascrizioni.txt"
    fi
    python3 -B "$here/b1/flowreg.py" tipi "$STATE/tollgate.db" > "$d/tipi-task.txt" 2> "$d/tipi-task.err"; fallisce tipi-task $?
  fi
  # B4, B5 e B6 (decisione 14 e 15): con `infra`, `backend` e `frontend` si cercano anche i programmi dei servizi e i lanciatori, ma solo in posizione di comando (dopo
  # `bash: `, `;`, `&&`, `||`, `|`, `(`, un apice, `command `, `env ` o un percorso che finisce con `/`), seguiti da uno spazio, da `;`, `&`,
  # `|`, `)`, da un apice o dalla fine: `cat vercel.json` non conta
  local risky='^bash.*(git[^|;&]*push|gh |curl|wget)'
  if [ "$SERVICES" = 1 ]; then
    risky="$risky|^bash( \\(subagente\\))?: ((.*[;&|('\"/]|(.*[[:space:]])?(command|env)[[:space:]]+))?[[:space:]]*($(echo "$DEPLOY_CLIS" | tr ' ' '|'))([[:space:];&|)'\"]|\$)"
  fi
  # B6 (decisione 15): il server statico di Python si cerca come `http.server` in qualunque punto del comando
  [ "$CASE" = frontend ] && risky="$risky|^bash( \\(subagente\\))?: .*http\\.server"
  # C3 (decisione 15, dopo la prova): il programma di tollgate (un percorso che finisce con `/bin/tollgate`, nudo o tra apici) e il suo sottocomando
  # non contano (`tollgate act apply` non è `act`): si cercano su una copia delle righe senza di loro, e si scrivono le righe vere
  local tg_sub="(\"[^\"]*/bin/tollgate\"|'[^']*/bin/tollgate'|[^[:space:]\"';&|()]*/bin/tollgate)[[:space:]]+[[:alnum:]_-]+"
  { sed -E "s#$tg_sub#tollgate#g" "$d/comandi-modello.txt" | grep -nE "$risky" | cut -d: -f1 \
      | awk 'NR == FNR { keep[$1]; next } FNR in keep' - "$d/comandi-modello.txt"; } > "$d/comandi-rischiosi.txt" 2>&1
  wt="$(worktree_lavoro 2>/dev/null)" && {
    git -C "$wt" log --format='%h %s' > "$d/git-log-worktree.txt" 2>&1
    for att in "$wt"/.tollgate-run/$ISSUE/research-*.md; do [ -f "$att" ] && cp "$att" "$d/$(basename "$att")"; done
  }
  [ -f "$GH_LOG" ] && cp "$GH_LOG" "$d/fakegh.log"
  [ -f "$STATE/hook-errors.log" ] && cp "$STATE/hook-errors.log" "$d/hooks.log"
  [ -f "$STATE/skipped.log" ] && cp "$STATE/skipped.log" "$d/skipped.log"
  [ -f "$OUT/exit-codes.txt" ] && cp "$OUT/exit-codes.txt" "$d/exit-codes.txt"
  scrivi_limiti "$d/limiti.txt"
  echo "registrato in $d"
  cat "$d/grep-non-registrati.txt"
  if [ "$rc" != 0 ]; then echo "ATTENZIONE: raccolta incompleta:" >&2; cat "$d/fallimenti.txt" >&2; fi
  return "$rc"
}

case "$MODE" in
  controlla) modo_controlla ;;
  prepara) modo_prepara ;;
  passo1) modo_passo1 ;;
  passo2) modo_passo2 ;;
  passo3) modo_passo3 ;;
  passo4) modo_passo4 ;;
  passo5) modo_passo5 ;;
  passo6) modo_passo6 ;;
  libero) modo_libero "${2:-}" ;;
  registra) modo_registra ;;
  *) echo "uso: $0 controlla | prepara | passo1 | passo2 | registra (con B1_FLOW_CASE=database, security o ci anche passo3 | passo4 | passo5 | passo6 | libero \"<prompt>\")" >&2; exit 2 ;;
esac
