import math
import tempfile
import unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

from fastapi.testclient import TestClient
import app as platform
from fraction_content import BANK, EXAMPLES
from fraction_study import ROOT


class ContentTest(unittest.TestCase):
    def test_every_item_against_independent_math(self):
        for q in BANK.values():
            with self.subTest(item=q.id):
                a,b,*rest = q.values
                if q.concept == 0:
                    k, = rest
                    answer = {"up": a*k, "down": a, "den": b*k}[q.kind]
                    self.assertEqual(Fraction(a,b), Fraction(a*k,b*k))
                    self.assertIn(f"{a*k}/{b*k}", q.solution)
                elif q.concept == 1:
                    f = Fraction(a,b)
                    answer = math.gcd(a,b) if q.kind=="gcd" else str(f)
                    self.assertIn(f"{f.numerator}/{f.denominator}", q.solution)
                    if q.kind=="reduce":
                        valid = [v for v in q.choices if Fraction(v)==f and math.gcd(*map(int,v.split("/")))==1]
                        self.assertEqual(valid,[q.answer])
                elif q.concept == 2:
                    first = next(n for n in range(1,a*b+1) if n%a==n%b==0)
                    answer = first*2 if q.kind=="next" else first
                    self.assertIn(f"{first}, {first*2}, {first*3}", q.solution)
                    if q.kind=="common":
                        self.assertEqual([s for s in q.choices if int(s)%a==int(s)%b==0], [q.answer])
                else:
                    c,d = rest
                    f,g = Fraction(a,b),Fraction(c,d)
                    sign = "<" if f<g else ">" if f>g else "="
                    den = math.lcm(b,d)
                    answer = sign if q.kind=="sign" else f"{f*den}, {g*den}"
                    self.assertIn(f"{a}/{b} {sign} {c}/{d}", q.solution)
                self.assertEqual(str(answer), q.answer)
                self.assertEqual(q.choices.count(q.answer),1)
                self.assertEqual(len(set(q.choices)), len(q.choices))
                self.assertTrue(q.hint and q.solution and len(q.choices)>=3)

    def test_twelve_examples(self):
        self.assertEqual([[BANK[k].answer for k in keys] for keys in EXAMPLES],
                         [["4","3","21"], ["2/3","6","5/7"], ["12","15","36"], ["<","6, 5","="]])


class StudyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.previous_data = platform.DATA
        platform.DATA = Path(self.tmp.name)
        self.client = TestClient(platform.app).__enter__()
        result = self.client.post("/auth/signup",json=dict(username="winter-test",name="테스트",password="pilot-student-test")).json()
        self.uid = result["user"]["id"]
        self.headers = {"Authorization":"Bearer "+result["token"]}
        self.s = self.client.get(ROOT,headers=self.headers).json()

    def tearDown(self):
        self.client.__exit__(None,None,None)
        platform.DATA = self.previous_data
        self.tmp.cleanup()

    def send(self, action, answer=""):
        response = self.client.post(ROOT,headers=self.headers,json=dict(action=action,answer=answer,revision=self.s["revision"]))
        self.assertEqual(response.status_code,200,response.text)
        self.s = response.json()

    def solve(self, correct=True):
        q = BANK[self.s["question"]["id"]]
        self.send("answer",q.answer if correct else next(x for x in q.choices if x != q.answer))
        self.assertEqual(self.s["feedback"]["correct"],correct)
        self.send("continue")
        return q

    def round(self, wrong=()):
        self.assertEqual(self.s["cursor"],0)
        return [self.solve(i not in wrong) for i in range(self.s["total"])]

    def lectures(self):
        for index in range(1,5):
            self.assertEqual(self.s["concept"]["index"],index)
            self.assertEqual(self.s["total"],3)
            self.round()
        self.assertEqual(self.s["phase"],"final")

    def test_full_pre_unlock_and_relogin(self):
        self.assertEqual(self.client.get(ROOT+"/next",headers=self.headers).status_code,403)
        self.send("pre")
        items = self.round()
        self.assertEqual(Counter(q.concept for q in items),dict.fromkeys(range(4),5))
        self.assertTrue(self.s["completed"])
        self.client.post("/auth/logout",headers=self.headers)
        token = self.client.post("/auth/login",json=dict(username="winter-test",password="pilot-student-test")).json()["token"]
        headers = {"Authorization":"Bearer "+token}
        self.assertEqual(self.client.get(ROOT,headers=headers).json(),self.s)
        self.assertEqual(self.client.get(ROOT+"/next",headers=headers).status_code,200)

    def test_pre_18_and_19_target_ten(self):
        for i in (1,2):
            with self.subTest(misses=i):
                if i==2:
                    fresh = platform.create_user("second","둘째","different-password")
                    self.headers = {"Authorization":"Bearer "+platform.session_for(fresh)["token"]}
                    self.s = self.client.get(ROOT,headers=self.headers).json()
                self.send("pre")
                initial = self.round(range(i))
                self.assertEqual((self.s["phase"],self.s["total"]),("pre_extra",10))
                extra = self.round()
                self.assertEqual(len(set(q.prompt for q in extra)),10)
                self.assertEqual(Counter(q.concept for q in extra),Counter(q.concept for q in initial[:i] for _ in range(10//i)))
                self.assertTrue(self.s["completed"])

    def test_low_pre_score_lecture_and_full_final(self):
        self.send("pre")
        self.round(range(3))
        self.lectures()
        self.round()
        self.assertEqual(self.s["phase"],"done")

    def test_missed_pre_remediation_returns_to_lecture(self):
        self.send("pre")
        self.round([0])
        self.round([0])
        self.assertEqual(self.s["phase"],"lecture")
        self.assertFalse(self.s["next_unlocked"])

    def test_final_18_and_twenty_targeted_problems(self):
        self.send("lecture")
        self.lectures()
        final = self.round([0,1])
        self.assertEqual((self.s["phase"],self.s["total"]),("final_extra",20))
        extra = self.round()
        self.assertEqual(Counter(q.concept for q in extra),Counter(q.concept for q in final[:2] for _ in range(10)))
        self.assertTrue(self.s["completed"])

    def test_final_19_and_unsuccessful_extra(self):
        self.send("lecture")
        self.lectures()
        self.round([3])
        self.assertEqual((self.s["phase"],self.s["total"]),("final_extra",10))
        self.round([4])
        self.assertEqual(self.s["phase"],"lecture")
        self.assertFalse(self.s["completed"])

    def test_low_final_score_restarts_lecture(self):
        self.send("lecture")
        self.lectures()
        self.round(range(3))
        self.assertEqual((self.s["phase"],self.s["concept"]["index"]),("lecture",1))

    def test_hint_restart_duplicate_submit_and_records(self):
        self.send("lecture")
        key = self.s["question"]["id"]
        self.send("hint")
        self.assertEqual(self.s["total"],4)
        self.assertTrue(self.s["question"]["hint"])
        platform.initialize()
        with TestClient(platform.app) as restarted:
            self.assertEqual(restarted.get(ROOT,headers=self.headers).json(),self.s)
        self.assertEqual(self.client.post(ROOT,headers=self.headers,json=dict(action="hint",revision=self.s["revision"])).status_code,422)
        payload = dict(revision=self.s["revision"],action="answer",answer=BANK[key].answer)
        with ThreadPoolExecutor(2) as pool:
            statuses = list(pool.map(lambda _: self.client.post(ROOT,headers=self.headers,json=payload).status_code, range(2)))
        self.assertEqual(sorted(statuses),[200,409])
        self.s = self.client.get(ROOT,headers=self.headers).json()
        self.assertTrue(self.s["feedback"]["correct"])
        self.send("continue")
        for _ in range(3): self.solve()
        self.assertEqual(self.s["concept"]["index"],2)
        self.assertEqual(self.client.get(ROOT+"/records",headers=self.headers).status_code,403)
        teacher = platform.create_user("pilot-admin","원장","teacher-password","instructor")
        instructor = {"Authorization":"Bearer "+platform.session_for(teacher)["token"]}
        self.assertEqual(self.client.get(ROOT,headers=instructor).status_code,403)
        summary = self.client.get(ROOT+"/records",headers=instructor).json()[0]
        self.assertEqual((summary["total"],summary["correct"],summary["concept"]),(4,4,"약분과 기약분수"))
        history = self.client.get(ROOT+"/records/"+self.uid,headers=instructor).json()["items"]
        self.assertTrue(history[-1]["hinted"])
        self.assertEqual(history[-1]["prompt"],BANK[key].prompt)
        other = platform.create_user("untouched","별도 학생","another-password")
        headers = {"Authorization":"Bearer "+platform.session_for(other)["token"]}
        self.assertEqual(self.client.get(ROOT,headers=headers).json()["phase"],"ready")
        self.assertEqual(self.client.get(ROOT+"/records/"+self.uid,headers=headers).status_code,403)
