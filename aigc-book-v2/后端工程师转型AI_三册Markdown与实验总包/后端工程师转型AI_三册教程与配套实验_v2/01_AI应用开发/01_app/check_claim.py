from casebook import SCENES, answer, grade

scene = next(s for s in SCENES if s.key == "gap")
out = answer(scene)
print(out["state"], grade(scene, out))
out["claims"][-1] = "事务必然已提交，可以直接告知用户。"
print(out["state"], grade(scene, out))
