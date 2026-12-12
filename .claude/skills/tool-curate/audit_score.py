#!/usr/bin/env python3
"""tool-curate / audit_score.py

버전 관리(Git 또는 SVN) 로그로 각 도구/스크립트의 "사용 빈도"를 측정해
audit_score(0~100)를 매기고, 자를 후보를 가리킨다.

핵심 설계 (출처: '도구 큐레이션' 챕터):
  - 도구는 쓰일 때마다 산출물 커밋으로 흔적을 남긴다. 그 흔적을 센다.
  - 두 가지 매칭을 병행한다.
      (1) 변경된 파일 경로가 도구 폴더/산출물 패턴에 속하면  -> 엄격(가중 2.0)
      (2) 커밋 메시지에 도구 이름/별칭이 들어가면          -> 느슨(가중 1.0)
  - 산출물 패턴(artifact)이 한 번도 안 잡힌 도구는 confidence=LOW.
    읽기 전용 도구(파일을 안 만드는 도구)가 여기 걸린다 -> 자동 후보에서 제외.
  - 점수는 "결정"이 아니라 "후보 좁히기"용. 마지막 판정은 사람이 한다.

파이썬 표준 라이브러리만 사용. 외부 패키지 불필요.

설정 파일(JSON) 예시 (tools.json):
  [
    {"name": "report-gen", "alias": ["report", "보고서"], "artifact": ["_report.md", "reports/"]},
    {"name": "kpi-sheet",  "alias": ["kpi"],            "artifact": ["_kpi.xlsx"]},
    {"name": "doc-reader", "alias": ["reader"],         "artifact": []}
  ]
  - name     : 도구 식별 이름(도구 폴더 이름과 같으면 경로 매칭이 잘 된다)
  - alias    : 커밋 메시지에 등장할 만한 별칭들(메시지 매칭용, 선택)
  - artifact : 산출물 파일/폴더 경로 조각(엄격 경로 매칭용). 읽기전용 도구는 [].

사용:
  python audit_score.py <repo_path> <tools.json> [--vcs git|svn] [--window 90] [--json]
"""
import sys
import json
import argparse
import datetime
import subprocess
from collections import defaultdict


def run(cmd, cwd=None):
    return subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True,
        check=True, encoding="utf-8", errors="replace",
    ).stdout


# --- VCS 로그 -> [(days_ago, msg, [paths]), ...] 통일 포맷으로 수집 ----------

def collect_git(repo, window_days):
    """git log를 파싱. 커밋당 메시지 + 변경 파일 경로를 모은다."""
    since = (datetime.datetime.now() - datetime.timedelta(days=window_days)).strftime("%Y-%m-%d")
    # %x00 = NUL 구분자. 커밋 경계는 고유 마커로.
    fmt = "--pretty=format:%x01%cI%x00%s%x02"
    out = run(["git", "log", f"--since={since}", "--name-only", fmt], cwd=repo)
    now = datetime.datetime.now(datetime.timezone.utc)
    commits = []
    for block in out.split("\x01"):
        block = block.strip()
        if not block:
            continue
        head, _, tail = block.partition("\x02")
        iso, _, msg = head.partition("\x00")
        try:
            date = datetime.datetime.fromisoformat(iso.strip())
        except ValueError:
            continue
        if date.tzinfo is None:
            date = date.replace(tzinfo=datetime.timezone.utc)
        days_ago = (now - date).days
        paths = [ln.strip() for ln in tail.splitlines() if ln.strip()]
        commits.append((days_ago, msg.lower(), paths))
    return commits


def collect_svn(repo, window_days, limit=2000):
    """svn log --xml -v 를 파싱. (원본 챕터의 SVN 경로)"""
    import xml.etree.ElementTree as ET
    out = run(["svn", "log", "--xml", "-v", "-l", str(limit), repo])
    root = ET.fromstring(out)
    now = datetime.datetime.now(datetime.timezone.utc)
    commits = []
    for entry in root.findall("logentry"):
        date_el = entry.find("date")
        if date_el is None or not date_el.text:
            continue
        date = datetime.datetime.fromisoformat(date_el.text.replace("Z", "+00:00"))
        days_ago = (now - date).days
        if days_ago > window_days:
            continue
        msg_el = entry.find("msg")
        msg = (msg_el.text if msg_el is not None and msg_el.text else "").lower()
        paths = [p.text for p in entry.findall("paths/path") if p.text]
        commits.append((days_ago, msg, paths))
    return commits


# --- 점수 계산 --------------------------------------------------------------

def score_tools(commits, tools, window_days):
    hits = defaultdict(list)        # name -> [(days_ago, weight), ...]
    artifact_seen = defaultdict(bool)  # name -> 엄격(경로/artifact) 매칭이 한 번이라도 있었나

    for days_ago, msg, paths in commits:
        if days_ago > window_days:
            continue
        low_paths = [(p or "").lower() for p in paths]
        for t in tools:
            name = t["name"].lower()
            arts = t.get("artifact", [])
            # 엄격 매칭: 도구 폴더 이름 또는 산출물 패턴이 변경 경로에 등장
            in_path = any(name in p for p in low_paths) or any(
                a.lower() in p for p in low_paths for a in arts
            )
            # 느슨 매칭: 커밋 메시지에 이름/별칭
            in_msg = name in msg or any(a.lower() in msg for a in t.get("alias", []))
            if in_path:
                hits[t["name"]].append((days_ago, 2.0))
                artifact_seen[t["name"]] = True
            elif in_msg:
                hits[t["name"]].append((days_ago, 1.0))

    rows = []
    for t in tools:
        nm = t["name"]
        h = hits[nm]
        has_artifact_def = bool(t.get("artifact"))
        # confidence: 산출물 패턴이 정의돼 있고 실제로 잡혔으면 HIGH, 아니면 LOW
        confidence = "HIGH" if (has_artifact_def and artifact_seen[nm]) else "LOW"
        # 산출물 패턴 자체가 정의돼 있으나 0히트면(=정말 안 씀) HIGH 유지(0점 후보가 됨)
        if has_artifact_def and not h:
            confidence = "HIGH"
        if not h:
            rows.append({"name": nm, "score": 0.0, "last_used": None,
                         "hits": 0, "confidence": confidence})
            continue
        # 최근 가중: 오늘이면 ~1.0, window 끝이면 ~0.1
        recency = sum(w * (1 - 0.9 * (d / window_days)) for d, w in h)
        last_used = min(d for d, _ in h)
        stale_penalty = max(0, (last_used - 14)) * 0.5   # 2주 넘게 안 쓰면 감점
        score = max(0.0, min(100.0, recency * 8 - stale_penalty))
        rows.append({"name": nm, "score": round(score, 1), "last_used": last_used,
                     "hits": len(h), "confidence": confidence})

    rows.sort(key=lambda r: r["score"])   # 오름차순 = 후보 먼저
    return rows


def verdict(r):
    if r["confidence"] == "LOW":
        return "수동 점검"
    if r["score"] == 0.0:
        return "큐레이션 후보"
    if r["score"] < 25:
        return "관찰"
    return "유지"


def main():
    ap = argparse.ArgumentParser(description="도구 사용 빈도 audit_score 측정")
    ap.add_argument("repo", help="저장소(작업 사본) 절대 경로")
    ap.add_argument("tools", help="도구 목록 JSON 경로")
    ap.add_argument("--vcs", choices=["git", "svn"], default="git")
    ap.add_argument("--window", type=int, default=90, help="측정 창(일), 기본 90")
    ap.add_argument("--json", action="store_true", help="JSON으로 출력")
    args = ap.parse_args()

    with open(args.tools, encoding="utf-8") as f:
        tools = json.load(f)

    if args.vcs == "git":
        commits = collect_git(args.repo, args.window)
    else:
        commits = collect_svn(args.repo, args.window)

    rows = score_tools(commits, tools, args.window)
    for r in rows:
        r["verdict"] = verdict(r)

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    print(f"# audit_score  (vcs={args.vcs}, window={args.window}d, commits={len(commits)})\n")
    print(f"{'tool':24}{'score':>7}{'last(d)':>9}{'hits':>6}  {'conf':<5} verdict")
    print("-" * 64)
    for r in rows:
        last = "-" if r["last_used"] is None else str(r["last_used"])
        print(f"{r['name']:24}{r['score']:>7}{last:>9}{r['hits']:>6}  "
              f"{r['confidence']:<5} {r['verdict']}")
    print("\n낮은 점수 + confidence=HIGH = 큐레이션 후보. LOW는 수동 점검(읽기전용일 수 있음).")
    print("점수는 후보를 좁힐 뿐, 자를지는 사람이 정한다.")


if __name__ == "__main__":
    main()
