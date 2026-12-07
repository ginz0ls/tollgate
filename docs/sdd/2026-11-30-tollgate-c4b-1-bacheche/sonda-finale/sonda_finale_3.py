"""S5: dal produttore a `fakegh` attraverso lo svuotatore (i task 2, 4, 5 e 6 insieme): scheda nuova, veto degli
effetti, chiusura; poi cosa resta nel registro di `fakegh` (token, titoli negli argomenti)."""
import json
import os
import tempfile
import shutil
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from tests.hookkit import sample
from tests.test_boards import REPO, TITLE, BoardsCase, card, meta, advance
from tests.test_ghops import _row
from tollgate_core import boards, ghdrain, ghops, ghqueue, phases

FAKEGH = Path(__file__).resolve()


class Sonda(BoardsCase):
    def setUp(self):
        super().setUp()
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-finale-s5-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.data, self.log = self.tmp / "data.json", self.tmp / "log.jsonl"
        self.data.write_text(json.dumps({
            "viewer": {"id": "U_prova", "login": "prova"}, "board_token": "PROVA-123",
            "board_scopes": "project, repo", "agent_scopes": "repo, read:org, gist, project",
            "open_issues": [_row(7), _row(8)], "projects": []}))
        env = mock.patch.dict(os.environ, {"TOLLGATE_GH": os.environ["SONDA_FAKEGH"],
                                           "TOLLGATE_FAKEGH_DATA": str(self.data),
                                           "TOLLGATE_FAKEGH_LOG": str(self.log)})
        env.start()
        self.addCleanup(env.stop)
        t = [1000.0]

        def sleep(s):
            t[0] += s
        for p in (mock.patch.object(ghops, "_sleep", sleep), mock.patch.object(ghops, "_clock", lambda: t[0]),
                  mock.patch.object(ghdrain, "_clock", lambda: t[0])):
            p.start()
            self.addCleanup(p.stop)

    def drain(self, lab):
        r = ghdrain.drain(lab.ts.state, budget=ghdrain.SYNC_BUDGET_S, force=True, now=lab.now)
        return r

    def board(self, title):
        data = json.loads(self.data.read_text())
        return next((p for p in data["projects"] if p["title"] == title), None)

    def show(self, label, lab):
        data = json.loads(self.data.read_text())
        for p in data["projects"]:
            fields = {f["id"]: f for f in p.get("fields") or []}
            print(f"  [{label}] Project «{p['title']}» n={p.get('number')} links={p.get('links')}")
            for f in p.get("fields") or []:
                if f.get("options"):
                    print("     opzioni di", f["name"], [o["name"] for o in f["options"]])
            for it in p.get("items") or []:
                vals = {}
                for fid, v in (it.get("values") or {}).items():
                    f = fields.get(fid, {})
                    if "singleSelectOptionId" in v:
                        v = next((o["name"] for o in f.get("options") or [] if o["id"] == v["singleSelectOptionId"]), v)
                    else:
                        v = next(iter(v.values()))
                    vals[f.get("name", fid)] = v
                c = it.get("content")
                print("     scheda", it.get("type"), {k: v for k, v in it.items() if k not in ("values", "id")} if not isinstance(c, dict) else c.get("title"), vals)

    def test_s5(self):
        lab = self.lab()
        self.kicked()
        post = sample("PostToolUse-Bash", session_id=lab.session, cwd=str(lab.wt),
                      tool_input={"command": "ls", "description": "x"},
                      tool_response={"stdout": "", "stderr": "", "interrupted": False})
        self.hook(lab, post)
        print("S5 primo svuotamento:", self.drain(lab))
        self.show("dopo il primo hook", lab)
        r = self.hook(lab, sample("PreToolUse-Bash", session_id=lab.session, cwd=str(lab.wt),
                                  tool_input={"command": "ssh a", "description": "x"}))
        print("S5 veto:", r.exit, "svuotamento:", self.drain(lab))
        self.show("dopo il veto", lab)
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now + timedelta(seconds=5)) \
            if False else None
        pending = lab.conn.execute("SELECT kind, state, error_class, attempts FROM gh_queue WHERE state <> 'done'").fetchall()
        print("S5 voci non chiuse:", [tuple(r) for r in pending])
        log = self.log.read_text() if self.log.exists() else ""
        print("S5 registro di fakegh: righe", len(log.splitlines()), "| PROVA-123 presente:", "PROVA-123" in log,
              "| titolo «flow · tollgate» in argv:",
              any(TITLE in " ".join(map(str, json.loads(l).get("argv", []))) for l in log.splitlines()))
        errs = lab.ts.dir / ghdrain.ERRORS_LOG
        print("S5 board-errors.log:", errs.read_text() if errs.exists() else "(assente)")
        syncs = [json.loads(r["data"]) for r in lab.conn.execute("SELECT data FROM events WHERE type='sync'")]
        print("S5 esiti dei sync:", sorted({(s["kind"], s["outcome"], s.get("error_class")) for s in syncs}))


if __name__ == "__main__":
    unittest.main()
