# 남은 일 대장 (`memory/open_items/`)

인계 · 회고에서 해결하지 못한 남은 일을 **항목 하나에 파일 하나**로 둡니다. 세션을 열 때마다 `open_items_line` 훅이 열린 항목을 사람별로 세어 한 줄로 알립니다.

- 대장에 넣은 것은 그 일의 **저장**이지 해결이 아닙니다. 항목은 근거(`resolved_by`) 없이 닫히지 않습니다.
- 다른 문서(인계 · 회고)는 항목을 `open_items/<이름>` 으로만 가리키고 내용을 옮겨 적지 않습니다.
- 머리말 = [`SCHEMA.md`](../../SCHEMA.md) §7. 예시 항목 하나는 가상입니다.

```
넣기     python tools/open_items.py add <이름> "<한 줄>" --owner me|ai|check|other:<누구> [--priority high]
기다림   python tools/open_items.py wait <이름> --until "<풀리는 조건>"
닫기     python tools/open_items.py close <이름> --by "<근거>" [--drop]
보기     python tools/open_items.py list   ·   검사  python tools/open_items.py check
```
