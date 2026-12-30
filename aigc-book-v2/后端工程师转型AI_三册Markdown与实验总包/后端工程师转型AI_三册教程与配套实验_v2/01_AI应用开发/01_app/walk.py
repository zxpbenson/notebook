from app import EVENT, classify, evidence, draft

q = "上次有过类似工单吗"
route = classify(q)
rows = evidence(EVENT, "north")
print(route)
print([(kind, row[0]) for kind, row in rows.items()])
print(draft(EVENT, "north", route)["state"])
