"""Export the question bank actually used by the server for independent editorial review."""
import argparse
import csv
from pathlib import Path
from fraction_content import BANK, CONCEPTS, EXAMPLES


def examples():
    lines = ["# 초5 약분과 통분 · 원장 검수용", "", "학생이 처음 만나는 기본 예제 12문항입니다. 표의 문항 ID로 서버 문항을 찾을 수 있습니다.", ""]
    for concept, keys in enumerate(EXAMPLES):
        title, explanation, formula = CONCEPTS[concept]
        lines += [f"## {concept+1}. {title}", "", explanation, "", f"**{formula}**", ""]
        for index, key in enumerate(keys, 1):
            q = BANK[key]
            lines += [f"### 예제 {index}", "", q.prompt, "", " · ".join(q.choices), "",
                      "| 항목 | 내용 |", "|---|---|", f"| 힌트 | {q.hint} |", f"| 정답 | {q.answer} |",
                      f"| 해설 | {q.solution} |", f"| 문항 ID | `{key}` |", ""]
    return "\n".join(lines)


def export_csv(path):
    with path.open("w",encoding="utf-8-sig",newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["문항 ID","개념","기본 예제","문제","보기","힌트","정답","해설"])
        for q in BANK.values():
            writer.writerow([q.id,CONCEPTS[q.concept][0],"예" if q.id in EXAMPLES[q.concept] else "",
                             q.prompt," | ".join(q.choices),q.hint,q.answer,q.solution])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--examples", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    if args.examples:
        args.examples.write_text(examples(), encoding="utf-8", newline="\n")
    if args.csv:
        export_csv(args.csv)
    if not args.examples and not args.csv:
        print(examples())
