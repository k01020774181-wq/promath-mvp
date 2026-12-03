"""Single-lesson local pilot. The API grades and commits one action per revision."""
import json
import random
import time
from collections import Counter
from fastapi import Depends, HTTPException, Query
from pydantic import BaseModel, Field
from fraction_content import BANK, CONCEPTS, EXAMPLES

ROOT = "/study/grade5-fractions"
NEXT = {"title": "분모가 다른 분수의 덧셈", "description": "두 분수의 분모가 다르면 먼저 통분합니다. 같은 크기의 조각이 되면 분모는 그대로 두고 분자끼리 더합니다.", "formula": "1/3 + 1/4 = 4/12 + 3/12 = 7/12"}
PHASES = {"ready": "시작 전", "pre": "사전 테스트", "pre_extra": "사전 보충", "lecture": "개념 학습", "final": "최종 테스트", "final_extra": "최종 보충", "done": "학습 완료"}


def schema(con):
    con.executescript("""
        CREATE TABLE IF NOT EXISTS fraction_progress_v1(
            user_id TEXT PRIMARY KEY REFERENCES users(id), revision INTEGER NOT NULL,
            state TEXT NOT NULL, updated REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS fraction_answers_v1(
            id INTEGER PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
            revision INTEGER NOT NULL, phase TEXT NOT NULL, concept INTEGER NOT NULL,
            item_id TEXT NOT NULL, prompt TEXT NOT NULL, submitted TEXT NOT NULL,
            answer TEXT NOT NULL, solution TEXT NOT NULL, correct INTEGER NOT NULL,
            hinted INTEGER NOT NULL, at REAL NOT NULL, UNIQUE(user_id, revision));
        CREATE INDEX IF NOT EXISTS fraction_answer_student ON fraction_answers_v1(user_id,id);
    """)


def initial():
    return dict(phase="ready", queue=[], cursor=0, missed=[], concept=0, hinted=False,
                feedback=None, notice="", revision=0)


def read(con, uid):
    row = con.execute("SELECT state FROM fraction_progress_v1 WHERE user_id=?", (uid,)).fetchone()
    return json.loads(row["state"]) if row else initial()


def batch(con, uid, counts, exclude=()):
    # Prefer unseen stems, including across test retries. Never repeat within a batch.
    seen = {row[0] for row in con.execute("SELECT DISTINCT prompt FROM fraction_answers_v1 WHERE user_id=?", (uid,))}
    choice = []
    excluded = {BANK[k].prompt for k in exclude}
    for concept, count in counts.items():
        pool = [q for q in BANK.values() if q.concept == concept and q.prompt not in excluded]
        random.SystemRandom().shuffle(pool)
        pool.sort(key=lambda q: q.prompt in seen or q.id in EXAMPLES[concept])
        unique = {}
        for q in pool:
            unique.setdefault(q.prompt, q.id)
        choice.extend(list(unique.values())[:count])
    random.SystemRandom().shuffle(choice)
    return choice


def set_round(s, phase, queue, notice):
    s.update(phase=phase, queue=list(queue), cursor=0, missed=[], hinted=False, notice=notice)


def lecture(s, concept, notice):
    s["concept"] = concept
    set_round(s, "lecture", EXAMPLES[concept], notice)


def finish_round(s, con, uid):
    phase = s["phase"]
    misses = s["missed"]
    if phase == "lecture":
        if s["concept"] < 3:
            lecture(s, s["concept"]+1, "")
        else:
            set_round(s, "final", batch(con, uid, dict.fromkeys(range(4), 5)), "네 개념을 모두 공부했습니다. 이제 최종 테스트입니다.")
    elif not misses:
        set_round(s, "done", [], "모두 맞혔습니다. 다음 차시가 열렸습니다.")
    elif phase in ("pre", "final") and len(misses) <= 2:
        counts = Counter(BANK[k].concept for k in misses)
        per_miss = 10 if phase == "final" else 10 // len(misses)
        counts = {k: v*per_miss for k,v in counts.items()}
        queue = batch(con, uid, counts, s["queue"])
        set_round(s, phase+"_extra", queue, f"20문항 중 {20-len(misses)}문항 정답입니다. 보충 {len(queue)}문항을 모두 맞히면 통과합니다.")
    else:
        score = len(s["queue"])-len(misses)
        lecture(s, 0, f"{len(s['queue'])}문항 중 {score}문항 정답입니다. 첫 개념부터 복습한 뒤 최종 테스트에 도전하세요.")


def view(s):
    phase = s["phase"]
    state = {k:s[k] for k in ("phase","cursor","revision","notice","feedback","hinted")}
    state.update(label=PHASES[phase], total=len(s["queue"]), completed=phase=="done",
                 next_unlocked=phase=="done", question=None, concept=None)
    if phase == "lecture":
        title, explanation, formula = CONCEPTS[s["concept"]]
        state["concept"] = dict(index=s["concept"]+1, title=title, explanation=explanation, formula=formula)
    if s["queue"] and not s["feedback"]:
        q = BANK[s["queue"][s["cursor"]]]
        state["question"] = dict(id=q.id, prompt=q.prompt, choices=q.choices, hint=q.hint if s["hinted"] else "")
    return state


class Action(BaseModel):
    revision: int = Field(ge=0)
    action: str = Field(max_length=16)
    answer: str = Field(default="", max_length=80)


def register(app, db, current_user, instructor):
    def student(user=Depends(current_user)):
        if user["role"] != "student":
            raise HTTPException(403, "학생 계정에서 학습할 수 있습니다.")
        return user["id"]

    @app.get(ROOT)
    def progress(uid=Depends(student)):
        with db() as con:
            return view(read(con, uid))

    @app.get(ROOT+"/next")
    def next_lesson(uid=Depends(student)):
        with db() as con:
            if read(con, uid)["phase"] != "done":
                raise HTTPException(403, "약분과 통분을 통과하면 열립니다.")
            return NEXT

    @app.post(ROOT)
    def change(body: Action, uid=Depends(student)):
        with db() as con:
            con.execute("BEGIN IMMEDIATE")
            s = read(con, uid)
            if body.revision != s["revision"]:
                raise HTTPException(409, "저장된 진도가 바뀌었습니다. 이어하기로 다시 열어 주세요.")
            phase = s["phase"]
            act = body.action
            if act in ("pre","lecture") and phase == "ready":
                if act == "pre":
                    set_round(s, "pre", batch(con, uid, dict.fromkeys(range(4),5)), "개념별 5문항입니다. 힌트 없이 풀어 보세요.")
                else:
                    lecture(s, 0, "")
            elif act == "continue" and s["feedback"]:
                s["feedback"] = None
            elif s["feedback"] or not s["queue"]:
                raise HTTPException(409, "현재 화면에서 사용할 수 없는 동작입니다.")
            else:
                q = BANK[s["queue"][s["cursor"]]]
                if act == "hint" and phase == "lecture" and not s["hinted"]:
                    # Long practice sessions may exhaust unseen items. Keep the active example distinct.
                    extra = batch(con, uid, {q.concept:1}, s["queue"][s["cursor"]:])
                    s["queue"].extend(extra)
                    s["hinted"] = True
                elif act == "answer" and body.answer in q.choices:
                    ok = body.answer == q.answer
                    con.execute("""INSERT INTO fraction_answers_v1
                        (user_id,revision,phase,concept,item_id,prompt,submitted,answer,solution,correct,hinted,at)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", (uid,s["revision"],phase,q.concept,q.id,q.prompt,body.answer,
                                                            q.answer,q.solution,ok,s["hinted"],time.time()))
                    s["feedback"] = dict(correct=ok, prompt=q.prompt, submitted=body.answer, answer=q.answer, solution=q.solution)
                    if not ok:
                        s["missed"].append(q.id)
                    s.update(cursor=s["cursor"]+1, hinted=False, notice="")
                    if s["cursor"] == len(s["queue"]):
                        finish_round(s, con, uid)
                else:
                    raise HTTPException(422, "현재 문항의 보기 또는 가능한 동작을 선택해 주세요.")
            s["revision"] += 1
            con.execute("""INSERT INTO fraction_progress_v1 VALUES(?,?,?,?)
                ON CONFLICT(user_id) DO UPDATE SET revision=excluded.revision,state=excluded.state,updated=excluded.updated""",
                        (uid,s["revision"],json.dumps(s, ensure_ascii=False),time.time()))
            return view(s)

    @app.get(ROOT+"/records")
    def records(user=Depends(instructor)):
        with db() as con:
            rows = con.execute("""SELECT u.id,u.name,u.username,p.state,COUNT(a.id) AS total,
                COALESCE(SUM(a.correct),0) AS correct FROM users u
                LEFT JOIN fraction_progress_v1 p ON p.user_id=u.id
                LEFT JOIN fraction_answers_v1 a ON a.user_id=u.id WHERE u.role='student'
                GROUP BY u.id ORDER BY u.name,u.username""")
            result = []
            for row in rows:
                s = json.loads(row["state"]) if row["state"] else initial()
                result.append(dict(id=row["id"],name=row["name"],username=row["username"],phase=PHASES[s["phase"]],
                                   cursor=s["cursor"],round_size=len(s["queue"]),correct=row["correct"],total=row["total"],
                                   concept=CONCEPTS[s["concept"]][0] if s["phase"]=="lecture" else "",completed=s["phase"]=="done"))
            return result

    @app.get(ROOT+"/records/{student_id}")
    def history(student_id: str, before: int = Query(default=0, ge=0), user=Depends(instructor)):
        with db() as con:
            rows = con.execute("""SELECT * FROM fraction_answers_v1 WHERE user_id=? AND (?=0 OR id<?)
                                  ORDER BY id DESC LIMIT 51""", (student_id,before,before)).fetchall()
            return dict(items=[dict(id=r["id"],phase=PHASES[r["phase"]],concept=CONCEPTS[r["concept"]][0],
                                    prompt=r["prompt"],submitted=r["submitted"],answer=r["answer"],solution=r["solution"],
                                    correct=bool(r["correct"]),hinted=bool(r["hinted"])) for r in rows[:50]],
                        before=rows[49]["id"] if len(rows)>50 else 0)
