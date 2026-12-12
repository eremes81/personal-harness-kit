#!/usr/bin/env python3
"""
decision_parser.py — 회의록(Markdown)에서 결정 4필드를 추출한다.

표준 라이브러리만 사용한다(외부 패키지 불필요).

추출 필드 4종:
  - decision  : 무엇을 정했는가 (필수)
  - owner     : 누가 책임지는가 (비면 [MISSING] 신고)
  - rationale : 왜 그렇게 정했는가
  - follow_up : 다음에 뭘 해야 하는가

owner가 비어 있으면 "[MISSING]"으로 표기하고 경고로 모은다.
추측해서 채우지 않는다.

사용법:
    python decision_parser.py 회의록.md
    python decision_parser.py 회의록.md --lint      # 양식 검사만
    python decision_parser.py 회의록.md --strict     # [MISSING] 있으면 종료코드 2

입력 회의록 양식(예):
    ---
    type: meeting
    date: 2026-05-18
    category: planning
    attendees: [홍길동, 김철수]
    ---
    ## 안건
    - ...
    ## 결정
    - D1: 무엇을 정했다. (소유자: 홍길동) [근거: 왜]
    - D2: 무엇을 정했다.
    ## 액션 아이템
    - @홍길동: 무엇을 한다 (~MM-DD)
    ## 다음 회의
    - ...
"""
import json
import re
import sys

# ── 양식 검사 규칙 (조직에 맞게 조정 가능) ──────────────────────────
REQUIRED_FRONTMATTER = ["type", "date", "category", "attendees"]
REQUIRED_SECTIONS = ["## 안건", "## 결정", "## 액션 아이템", "## 다음 회의"]

# owner를 표기하는 한/영 라벨. 회의록 작성 습관에 맞게 추가하면 된다.
OWNER_LABELS = ["소유자", "담당", "주인", "owner", "책임"]
RATIONALE_LABELS = ["근거", "이유", "rationale", "왜"]


def split_frontmatter(text):
    """선두 YAML frontmatter를 (dict, 본문)으로 가른다. 표준 라이브러리만 사용."""
    fm = {}
    body = text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.DOTALL)
    if m:
        block, body = m.group(1), m.group(2)
        for line in block.splitlines():
            if ":" not in line:
                continue
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip()
            # [a, b, c] 형태는 리스트로
            if val.startswith("[") and val.endswith("]"):
                items = [x.strip() for x in val[1:-1].split(",") if x.strip()]
                fm[key] = items
            else:
                fm[key] = val
    return fm, body


def extract_section(body, header):
    """'## 헤더' 다음부터 다음 '## ' 직전까지의 블록을 돌려준다."""
    lines = body.splitlines()
    out, capturing = [], False
    for line in lines:
        if line.strip() == header:
            capturing = True
            continue
        if capturing and line.startswith("## "):
            break
        if capturing:
            out.append(line)
    return "\n".join(out)


def lint(text):
    """양식 검사. 위반 메시지 리스트를 돌려준다(빈 리스트 = 통과)."""
    fm, body = split_frontmatter(text)
    errors = []
    for key in REQUIRED_FRONTMATTER:
        if key not in fm:
            errors.append(f"frontmatter 누락: {key}")
    for section in REQUIRED_SECTIONS:
        if section not in body:
            errors.append(f"섹션 누락: {section}")
    if "## 결정" in body:
        block = extract_section(body, "## 결정")
        slots = [l for l in block.splitlines() if re.match(r"\s*-\s*D\d+", l)]
        if not slots:
            errors.append("결정 슬롯 비어 있음 (- D1:, - D2: ... 형식 필요)")
    return errors


def _grab_label(text, labels):
    """'(라벨: 값)' 또는 '[라벨: 값]' 패턴에서 첫 매칭 값을 돌려준다. 없으면 None."""
    label_alt = "|".join(re.escape(l) for l in labels)
    m = re.search(r"[\(\[]\s*(?:%s)\s*[:：]\s*([^\)\]]+)[\)\]]" % label_alt, text)
    return m.group(1).strip() if m else None


def _strip_annotations(text):
    """결정 본문에서 (소유자:..)·[근거:..] 같은 주석 괄호를 떼어 핵심 문장만 남긴다."""
    text = re.sub(r"[\(\[][^\)\]]*[:：][^\)\]]*[\)\]]", "", text)
    return text.strip().rstrip(".") .strip()


def parse(text, source_name="(stdin)"):
    """결정 슬롯에서 4필드를 추출해 dict 리스트를 돌려준다."""
    fm, body = split_frontmatter(text)
    block = extract_section(body, "## 결정")
    action_block = extract_section(body, "## 액션 아이템")

    decisions = []
    for line in block.splitlines():
        m = re.match(r"\s*-\s*(D\d+)\s*[:：]\s*(.+)$", line)
        if not m:
            continue
        did, rest = m.group(1), m.group(2).strip()

        owner = _grab_label(rest, OWNER_LABELS)
        rationale = _grab_label(rest, RATIONALE_LABELS)
        decision_text = _strip_annotations(rest)

        # follow_up: 액션 아이템 중 이 owner를 멘션한 첫 줄을 연결(있으면)
        follow_up = None
        if owner:
            for a in action_block.splitlines():
                if owner in a and a.strip().startswith(("-", "*")):
                    follow_up = a.strip().lstrip("-* ").strip()
                    break

        decisions.append({
            "id": did,
            "decision": decision_text,
            "owner": owner if owner else "[MISSING]",
            "rationale": rationale,        # 없으면 None (추측 금지)
            "follow_up": follow_up,        # 없으면 None
            "source_meeting": source_name,
            "category": fm.get("category"),
        })
    return decisions


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    flags = {a for a in argv[1:] if a.startswith("--")}
    if not args:
        print(__doc__)
        return 1
    path = args[0]
    with open(path, encoding="utf-8") as f:
        text = f.read()
    name = path.replace("\\", "/").split("/")[-1]

    errors = lint(text)
    if "--lint" in flags:
        if errors:
            print("[FAIL] 양식 위반:")
            for e in errors:
                print("  -", e)
            return 1
        print(f"[OK] {name}: frontmatter/섹션/결정 슬롯 양식 통과.")
        return 0

    if errors:
        print("[WARN] 양식 위반이 있어 추출이 불완전할 수 있습니다:")
        for e in errors:
            print("  -", e)

    decisions = parse(text, name)
    print(json.dumps(decisions, ensure_ascii=False, indent=2))

    missing = [d["id"] for d in decisions if d["owner"] == "[MISSING]"]
    if missing:
        print(
            f"\n[WARN] owner=[MISSING]: {', '.join(missing)} "
            f"— 주인 없는 결정. pending 생성 보류, 작성자에게 반려.",
            file=sys.stderr,
        )
        if "--strict" in flags:
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
