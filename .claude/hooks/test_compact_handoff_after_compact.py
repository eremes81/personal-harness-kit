"""compact_handoff.py 압축 뒤 인계 미완 알림 자체 시험."""
import importlib.util
import io
import json
import sys
import tempfile
from pathlib import Path

HOOK = Path(__file__).resolve().parent / "compact_handoff.py"
spec = importlib.util.spec_from_file_location("ch", str(HOOK))
ch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ch)

tmp = Path(tempfile.mkdtemp())
ch.STATE_DIR = tmp
tp = tmp / "t.jsonl"
tp.write_text("", encoding="utf-8")
SID = "00000000-test-0000-0000-000000000000"
fails = []


def run(payload):
    buf, old = io.StringIO(), sys.stdout
    sys.stdout = buf
    try:
        ch.cmd_gate(payload)
    finally:
        sys.stdout = old
    return buf.getvalue()


def base(**kw):
    p = {"session_id": SID, "transcript_path": str(tp), "hook_event_name": "Stop"}
    p.update(kw)
    return p


st = {"session": SID, "covered": [], "handoffs": [], "snapshots": [], "done": None,
      "after_compact": {"open": 3, "ts": "2026-11-27 18:30", "reminded": None}}
ch.save_state(st)

out = run(base(hook_event_name="PostToolUse"))
if "decision" in out:
    fails.append("posttooluse-should-not-block")
out = run(base(stop_hook_active=True))
if out:
    fails.append("stop_hook_active-should-not-block")
out = run(base())
try:
    d = json.loads(out)
    if d.get("decision") != "block" or "압축 뒤 인계 미완" not in d.get("reason", ""):
        fails.append("first-stop-should-block")
except ValueError:
    fails.append("first-stop-no-json:" + out[:80])
out = run(base())
if "decision" in out:
    fails.append("second-stop-should-not-block")

st = ch.load_state(SID)
st["after_compact"]["reminded"] = None
st["done"] = {"path": "x", "rev": "r1"}
ch.save_state(st)
out = run(base())
if "decision" in out:
    fails.append("after-done-should-not-block")

src = HOOK.read_text(encoding="utf-8")
if "사용자의 다음 요청을 처리하기 전에 아래 순서로 이것부터 끝내세요" in src:
    fails.append("old-resume-text-remains")
if 'st.pop("after_compact", None)' not in src:
    fails.append("done-does-not-clear")

print("selftest", "PASS" if not fails else "FAIL", fails)
sys.exit(1 if fails else 0)
