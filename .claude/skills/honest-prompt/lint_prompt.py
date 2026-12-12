#!/usr/bin/env python3
"""honest-prompt 슬롯 린터.

4슬롯(컨텍스트·출력 형식·환각 차단·검증 요청)이 프롬프트에 다 들어갔는지
표지(label) 단위로 검사한다. 파이썬 표준 라이브러리만 사용한다.

사용법:
  python lint_prompt.py prompt.txt          # 파일 검사
  cat prompt.txt | python lint_prompt.py    # stdin 검사
  python lint_prompt.py --template          # 빈 4슬롯 템플릿 출력

종료 코드: 0 = 4슬롯 모두 존재, 1 = 하나 이상 누락, 2 = 입력 없음/오류.

주의: 표지 존재만 검사한다. 슬롯 안 내용의 품질은 판단하지 않는다.
"""

import re
import sys

# Windows 콘솔 기본 인코딩(cp949)에서도 한글 입출력이 깨지지 않도록 UTF-8 고정.
# Python 3.7+ 의 reconfigure 사용. 표준 라이브러리만 쓴다.
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# 각 슬롯: (표시명, 슬롯 번호, 누락 시 경고, 매칭 정규식 목록)
# 한글 표지 + 흔한 영문 동의어 + 동그라미 숫자/괄호 숫자 표기를 모두 허용한다.
SLOTS = [
    (
        "컨텍스트",
        "①",
        "컨텍스트가 없어 AI가 일반론 평균치 답을 줄 수 있습니다.",
        [r"컨텍스트", r"배경", r"대상\s*[:：]", r"근거\s*범위", r"\bcontext\b"],
    ),
    (
        "출력 형식",
        "②",
        "출력 형식이 없어 답 형식이 매번 달라 검수가 힘들 수 있습니다.",
        [r"출력\s*형식", r"형식\s*[:：]", r"output\s*format", r"\bformat\b"],
    ),
    (
        "환각 차단",
        "③",
        "환각 차단 슬롯이 없어 AI가 자료 밖을 지어낼 수 있습니다.",
        [
            r"환각\s*차단",
            r"지어내지\s*마",
            r"지어내지\s*말",
            r"자료\s*밖",
            r"자료없음",
            r"hallucinat",
            r"make\s*up",
        ],
    ),
    (
        "검증 요청",
        "④",
        "검증 요청 슬롯이 없어 출력을 사람이 처음부터 다 읽어야 합니다.",
        [
            r"검증\s*요청",
            r"부합\s*/?\s*위반",
            r"자기\s*검증",
            r"확신.{0,6}★",
            r"★",
            r"verif",
            r"self[-\s]?check",
        ],
    ),
]

TEMPLATE = """[컨텍스트 — 슬롯 ①]
- 대상:     [무엇/누구에 대한 답인가]
- 말투/형식: [어조·문체]
- 근거 범위: [무엇을 보고 답하나. 모르는 영역은 명시]
- 금지:     [절대 쓰면 안 되는 것]
- 관계:     [화자-상대 관계·톤]
[참고 자료] (있으면 여기 붙임)

위 자료를 보고 [원하는 산출물]을 작성해 줘.

[출력 형식 — 슬롯 ②]
정확히 [N]개, [한 줄에 하나 / 표 / 문단] 형식, 각 [길이 제한].
[각 항목 라벨이 필요하면 명시]. 군더더기 설명은 빼고.

[환각 차단 — 슬롯 ③]
위 [참고 자료]에 있는 것만 써. 자료에 없는 사실·수치·조건을 지어내지 마.
자료에 없는데 필요하면 '[자료없음: 무엇이 필요한지]'로 표시해.

[검증 요청 — 슬롯 ④]
산출물 아래에, 위 [근거 범위·금지] 기준 각각에 대해 부합/위반을 한 줄씩 적어.
확신이 안 서는 항목엔 ★를 달고 그 이유를 한 줄로 써.
"""


def lint(text):
    """텍스트에서 각 슬롯 존재 여부를 (이름, 번호, 존재, 경고) 리스트로 반환."""
    results = []
    for name, num, warn, patterns in SLOTS:
        found = any(re.search(p, text, re.IGNORECASE) for p in patterns)
        results.append((name, num, found, warn))
    return results


def main(argv):
    if "--template" in argv:
        sys.stdout.write(TEMPLATE)
        return 0

    args = [a for a in argv if not a.startswith("--")]
    if args:
        path = args[0]
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            sys.stderr.write("파일을 읽을 수 없습니다: %s (%s)\n" % (path, e))
            return 2
        source = path
    else:
        if sys.stdin.isatty():
            sys.stderr.write(
                "입력이 없습니다. 파일 경로를 주거나 stdin으로 파이프하세요.\n"
                "  python lint_prompt.py prompt.txt\n"
                "  cat prompt.txt | python lint_prompt.py\n"
                "  python lint_prompt.py --template\n"
            )
            return 2
        text = sys.stdin.read()
        source = "(stdin)"

    results = lint(text)
    print("[honest-prompt 린트] %s" % source)
    missing = []
    for name, num, found, warn in results:
        mark = "O" if found else "X"
        label = "%-5s" % name
        line = "  %s %s (슬롯 %s)" % (mark, label, num)
        if not found:
            line += "   <- 누락"
            missing.append((name, warn))
        print(line)

    for name, warn in missing:
        print("경고: %s" % warn)

    if missing:
        n = len(missing)
        print("종료 코드 1 (슬롯 %d개 누락)" % n)
        return 1
    print("종료 코드 0 (4슬롯 모두 존재)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
