"""Grade 5 fraction bank, version 1. Do not reassign published item IDs."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import gcd, lcm
from random import Random

CONCEPTS = [
    ("분수의 기본 성질", "같은 크기의 피자 한 판을 떠올려 보세요. 3조각 중 2조각을 칠하고 각 조각을 다시 반으로 나누면 칠한 부분은 6조각 중 4조각입니다. 분모와 분자에 같은 자연수를 곱하거나 공약수로 나누면 분수의 크기는 그대로입니다.", "2/3 = (2 × 2)/(3 × 2) = 4/6"),
    ("약분과 기약분수", "분자와 분모를 1보다 큰 공약수로 나누는 것을 약분이라고 합니다. 더 약분할 수 없는 분수가 기약분수입니다. 최대공약수로 나누면 한 번에 기약분수가 됩니다.", "12/18 = (12 ÷ 6)/(18 ÷ 6) = 2/3"),
    ("공통분모와 최소공배수", "두 분모의 공배수는 공통분모로 쓸 수 있습니다. 4의 배수 4, 8, 12, …와 6의 배수 6, 12, …에서 처음 겹치는 수는 12입니다. 최소공배수는 가장 작은 공통분모입니다.", "4와 6의 공통분모는 12, 24, 36, …"),
    ("통분과 분수의 크기 비교", "두 분수의 크기를 각각 유지하면서 분모를 같게 만드는 것이 통분입니다. 같은 크기의 조각으로 맞추면 분자가 클수록 더 큰 분수입니다. 분자도 같으면 두 분수는 같습니다.", "2/3 = 8/12, 3/4 = 9/12 이므로 2/3 < 3/4"),
]


@dataclass(frozen=True)
class Item:
    id: str
    concept: int
    kind: str
    values: tuple
    prompt: str
    choices: tuple
    answer: str
    hint: str
    solution: str


BANK = {}
EXAMPLES = [[] for _ in CONCEPTS]


def add(concept, kind, values, prompt, answer, other, hint, solution, example=False):
    key = f"v1.{concept + 1}.{kind}." + ".".join(map(str, values))
    answer = str(answer)
    choices = list(dict.fromkeys(map(str, [answer, *other])))
    choices = choices[:4]
    Random(key).shuffle(choices)
    BANK[key] = Item(key, concept, kind, values, prompt, tuple(choices), answer, hint, solution)
    if example:
        EXAMPLES[concept].append(key)


def numbers(n):
    return (n + 1, max(1, n - 1), n + 2, n + 3)


def equivalence(a, b, k, kind, example=False):
    if kind == "up":
        prompt, ans = f"{a}/{b} = □/{b*k}입니다. □에 들어갈 수는?", a*k
        hint = f"분모 {b}에 몇을 곱하면 {b*k}이 될까요?"
    elif kind == "down":
        prompt, ans = f"{a*k}/{b*k} = □/{b}입니다. □에 들어갈 수는?", a
        hint = f"분모 {b*k}를 {b}로 만들 때 나눈 수를 찾으세요."
    else:
        prompt, ans = f"{a}/{b} = {a*k}/□입니다. □에 들어갈 수는?", b*k
        hint = "분자에 곱한 수를 분모에도 곱하세요."
    solution = (f"분자와 분모를 각각 {k}로 나누면 {a*k}/{b*k} = {a}/{b}입니다."
                if kind == "down" else f"분자와 분모에 각각 {k}를 곱하면 {a}/{b} = {a*k}/{b*k}입니다.")
    add(0, kind, (a,b,k), prompt, ans, numbers(ans), hint, solution, example)


def reduction(a, b, k, kind, example=False):
    n, d = a*k, b*k
    solution = f"{n}과 {d}의 최대공약수는 {k}입니다. {n} ÷ {k} = {a}, {d} ÷ {k} = {b}이므로 기약분수는 {a}/{b}입니다."
    if kind == "gcd":
        prompt, ans, other = f"{n}/{d}를 한 번에 기약분수로 만들려면 분자와 분모를 각각 얼마로 나눌까요?", k, numbers(k)
    else:
        prompt, ans = f"{n}/{d}를 기약분수로 나타내세요.", f"{a}/{b}"
        other = [f"{a}/{d}", f"{n}/{b}", f"{n}/{d}"]
    add(1, kind, (n,d), prompt, ans, other, "분자와 분모를 모두 나누어떨어지게 하는 가장 큰 수를 찾으세요.", solution, example)


def denominators(a, b, kind, example=False):
    m = lcm(a,b)
    if kind == "next":
        prompt, ans = f"분모가 {a}, {b}인 두 분수의 공통분모 중 두 번째로 작은 자연수는?", 2*m
    elif kind == "common":
        prompt, ans = f"다음 중 {a}와 {b}의 공배수로, 공통분모로 쓸 수 있는 수는?", m
    else:
        prompt, ans = f"분모가 {a}, {b}인 두 분수를 통분할 때 가장 작은 공통분모는?", m
    solution = (f"{a}의 배수를 쓰면 " + ", ".join(str(i) for i in range(a,m+1,a))
                + f"입니다. 이 중 {b}의 배수가 처음 나오는 수는 {m}입니다. 공통분모는 {m}, {2*m}, {3*m}, …입니다.")
    other = [m-1,m+1,2*m-1] if kind == "common" else numbers(ans)
    add(2, kind, (a,b), prompt, ans, other, f"{a}와 {b}의 배수를 작은 수부터 나란히 써 보세요.", solution, example)


def compare(a, b, c, d, kind, example=False):
    m = lcm(b,d)
    left, right = a*(m//b), c*(m//d)
    sign = ">" if left > right else "<" if left < right else "="
    solution = f"{a}/{b} = {left}/{m}, {c}/{d} = {right}/{m}입니다. 분자를 비교하면 {left} {sign} {right}이므로 {a}/{b} {sign} {c}/{d}입니다."
    if kind == "sign":
        prompt, ans, other = f"{a}/{b} □ {c}/{d}에서 □에 알맞은 기호는?", sign, ("<","=",">")
    else:
        prompt, ans = f"{a}/{b}와 {c}/{d}를 분모 {m}으로 통분하세요. 두 분자를 순서대로 고르세요.", f"{left}, {right}"
        other = [f"{left+1}, {right}", f"{left}, {right+1}", f"{left+1}, {right+1}"]
    add(3, kind, (a,b,c,d), prompt, ans, other, f"공통분모 {m}을 만들 때 각 분모에 곱하는 수를 분자에도 곱하세요.", solution, example)


for a,b,k,kind in [(2,3,2,"up"), (3,5,3,"down"), (4,7,3,"den")]:
    equivalence(a,b,k,kind,True)
for a,b,k,kind in [(2,3,4,"reduce"), (3,4,6,"gcd"), (5,7,3,"reduce")]:
    reduction(a,b,k,kind,True)
for a,b,kind in [(4,6,"min"), (3,5,"common"), (6,9,"next")]:
    denominators(a,b,kind,True)
for a,b,c,d,kind in [(2,3,3,4,"sign"), (3,5,1,2,"pair"), (2,3,4,6,"sign")]:
    compare(a,b,c,d,kind,True)

# Practice, assessments and targeted remediation draw from the same reviewed bank.
for b in range(3,11):
    for a in range(1,b):
        if gcd(a,b) != 1:
            continue
        for k in range(2,6):
            for kind in ("up","down","den"):
                equivalence(a,b,k,kind)
            for kind in ("reduce","gcd"):
                reduction(a,b,k,kind)
for b,d in combinations(range(2,13),2):
    for kind in ("min","common","next"):
        denominators(b,d,kind)
    for a in range(1,b):
        c = max(1,min(d-1,round(Fraction(a*d,b))))
        for kind in ("pair","sign"):
            compare(a,b,c,d,kind)
