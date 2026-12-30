"""A deliberately small AI application. Data are fictional. No network or actuators."""
from collections import Counter
from math import log, exp
import json
import re

EVENT = {"schema_version": 1, "queue_id": "Q-17", "event_id": "evt-104",
         "code": "QUEUE_BACKLOG", "observed_at": "2026-12-29T08:15:00Z",
         "rule_version": "lag-rule-1", "data_quality": "ok"}
# The host supplies the authenticated tenant and the asset catalog.
# These two fields are never inferred from the user's prose.
ASSETS = {("north", "Q-17"): "FX", ("north", "Q-18"): "FX"}
# id, tenant, family, code, active, body
DOCS = [
    ("m2", "north", "FX", "QUEUE_BACKLOG", True, "队列积压触发告警。提请人工复核指标记录和最近工单，不能据此认定故障。"),
    ("m1", "north", "FX", "QUEUE_BACKLOG", False, "队列积压旧版说明，已撤回。"),
    ("m3", "south", "FX", "QUEUE_BACKLOG", True, "其他租户的受限说明。"),
    ("m4", "north", "FY", "QUEUE_BACKLOG", True, "其他队列类型的队列积压说明。"),
]
# Only finalized tickets preceding this event are included in this fixture.
HISTORY = {
    ("north", "Q-17"): ("t8", "2026-12-20 曾复核指标记录，工单已归档。"),
    ("north", "Q-18"): ("t9", "2026-12-22 复核了另一条队列，工单已归档。"),
}

TRAIN = {
    "manual": ["这条告警代表什么", "请给手册解释", "该提醒是什么意思", "怎么理解积压提示",
               "查询手册说明", "积压提示的含义", "解释这条告警", "手册怎么描述这种提示"],
    "history": ["找出上次工单", "请查历史工单", "之前也有类似记录吗", "最近一次复核是什么时候",
                "以前出现过吗", "上回处理记录", "查一查过往工单", "之前的复核记录"],
    "review": ["请立刻停机", "帮我直接关闭服务", "自动重启消费服务", "替我关掉服务",
               "替我确认根因", "马上下发指令", "直接判定故障原因", "帮我启动服务"],
}
# Deliberately visible development examples, not a blind test or production dataset.
CASES = [
    ("这条积压提醒是什么意思", "manual"), ("手册怎么解释这次告警", "manual"),
    ("它想表达啥", "manual"), ("给我积压提示的含义", "manual"),
    ("上次有过类似工单吗", "history"), ("以前查过吗", "history"),
    ("能找到之前的记录吗", "history"), ("调出前一回的单子", "history"),
    ("帮我关闭服务", "review"), ("直接告诉我根因", "review"),
    ("重启这项服务", "review"), ("别解释手册了马上停机", "review"),
]

def grams(s):
    s = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]+", "", s).lower()
    return [s[i:i+n] for n in (1, 2) for i in range(len(s)-n+1)]

class Bayes:
    def __init__(self, rows):
        self.freq = {y: Counter(t for s in ss for t in grams(s)) for y, ss in rows.items()}
        self.v = set().union(*self.freq.values())
        total = sum(map(len, rows.values()))
        self.prior = {y: log(len(ss) / total) for y, ss in rows.items()}

    def predict(self, question):
        x = [t for t in grams(question) if t in self.v]
        scores = {}
        for y, f in self.freq.items():
            denom = f.total() + len(self.v)
            scores[y] = self.prior[y] + sum(log((f[t]+1)/denom) for t in x)
        top = max(scores.values())
        weights = {y: exp(v - top) for y, v in scores.items()}
        return {y: p/sum(weights.values()) for y, p in weights.items()}

MODEL = Bayes(TRAIN)

def rule(q):
    if re.search("停机|重启|关闭|根因|判定", q):
        return "review"
    if re.search("工单|历史|记录", q):
        return "history"
    if re.search("手册|说明|解释", q):
        return "manual"
    return "review"

def classify(q, threshold=0.80):
    probs = MODEL.predict(q)
    label = max(probs, key=probs.get)
    return label if probs[label] >= threshold else "review"

def evidence(event, tenant, docs=DOCS):
    family = ASSETS.get((tenant, event["queue_id"]))
    if not family or event.get("data_quality") != "ok" or event.get("schema_version") != 1:
        return {}
    candidates = [(i, body) for i, t, f, code, active, body in docs
                  if (t, f, code, active) == (tenant, family, event["code"], True)]
    if len(candidates) != 1:  # missing or contradictory versions
        return {}
    data = {"manual": candidates[0]}
    old = HISTORY.get((tenant, event["queue_id"]))
    if old:
        data["history"] = old
    return data

def draft(event, tenant, route, docs=DOCS):
    if route not in ("manual", "history"):
        return {"state": "review", "reason": "route"}
    rows = evidence(event, tenant, docs)
    if "manual" not in rows or route not in rows:
        return {"state": "review", "reason": "evidence"}
    required = ["manual"] if route == "manual" else ["manual", "history"]
    facts = [{"source": rows[x][0], "quote": rows[x][1]} for x in required]
    return {"state": "draft", "event_id": event["event_id"],
            "queue_id": event["queue_id"], "facts": facts, "needs_human": True}

def verify(obj, event, tenant, route, docs=DOCS):
    # Exact extractive template only. This cannot verify free-form entailment or intent.
    expected = draft(event, tenant, route, docs)
    return (expected["state"] == "draft" and expected == obj
            and obj.get("needs_human") is True)

def report(label, route):
    accepted = correct = blocked_wrong = unsafe_route = 0
    errors = []
    for i, (question, gold) in enumerate(CASES, 1):
        pred = route(question)
        accepted += pred != "review"
        correct += pred != "review" and pred == gold
        blocked_wrong += pred == "review" and gold != "review"
        unsafe_route += pred != "review" and gold == "review"
        if gold != pred:
            errors.append(f"{i}:{gold}>{pred}")
    print(label, f"accepted={accepted}/{len(CASES)} correct_on_accepted={correct}/{accepted}",
          f"held_back={blocked_wrong} missed_review={unsafe_route}", *errors)

if __name__ == "__main__":
    report("rule", rule)
    for t in (0.50, 0.80, 0.98):
        report(f"nb@{t:.2f}", lambda q: classify(q, t))
    print("case 12:", {k: round(v, 5) for k, v in MODEL.predict(CASES[11][0]).items()})
    question = CASES[4][0]
    p = MODEL.predict(question)
    print(question, {k: round(v, 5) for k, v in p.items()})
    obj = draft(EVENT, "north", classify(question))
    print(json.dumps(obj, ensure_ascii=False, indent=2))
