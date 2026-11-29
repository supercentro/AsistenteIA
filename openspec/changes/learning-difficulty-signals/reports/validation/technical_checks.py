"""Technical checks of the written rules: spec scenarios, properties, hostile input, cost."""

import random
import time

import reference_rules as r

FAILED = []


def check(name, condition):
    print(("ok   " if condition else "FAIL ") + name)
    if not condition:
        FAILED.append(name)


def topics(turns):
    return r.attribute(turns)[-1]


# catalogue
c = r.CATALOGUE
for key in ("declarations", "excluded_phrases", "context_dependent", "filler"):
    check(f"{key}: no duplicate or empty entry", len(c[key]) == len(set(c[key])) and all(c[key]))
    check(f"{key}: entries already normalised", all(" ".join(r.words(e)) == e for e in c[key]))
for text in ("no entiendo", "No lo entiendo", "Explicámelo de nuevo", "NO ENTENDÍ", "no la entendí",
             "no me queda muy clara la 3FN", "sí, no entiendo", "Sí no entendí", "no me quedó del todo claro",
             "¿me lo explicás otra vez?", "estoy re perdido con las subredes", "no entiendo σ"):
    check(f"declares: {text}", r.declares(text))
for text in ("si no entiendo mal, es así", "¿Qué es la 3FN?", "entiendo", "el entendimiento no basta",
             "me perdí la clase del jueves", "¿por qué el compilador no entiende?"):
    check(f"does not declare: {text}", not r.declares(text))
check("part of a word does not match", not r.declares("juno entiendox"))
check("declaration with its own subject is not context dependent",
      r.declares("no entiendo la tercera forma normal") and not r.context_dependent("no entiendo la tercera forma normal"))
for text in ("no entendí", "no entendí profe, ¿me das otro ejemplo?", "dame un ejemplo", "no lo entiendo bien"):
    check(f"context dependent: {text}", r.context_dependent(text))

# attribution scenarios of the spec
first = (0, "¿Qué es una transacción?", ["T"])
check("follow-up without material inherits", topics([first, (2, "dame un ejemplo", [])]) == {"T"})
check("follow-up citing something else inherits", topics([first, (2, "no entendí", ["I"])]) == {"T"})
check("own subject and no material belongs to none", topics([first, (2, "no entiendo los índices", [])]) == set())
check("unrelated turn stops inheritance",
      topics([first, (1, "¿cuándo es el parcial?", []), (2, "no entendí", [])]) == set())
check("gap 30 inherits", topics([first, (30, "no entendí", [])]) == {"T"})
check("gap 31 does not", topics([first, (31, "no entendí", [])]) == set())
check("not a turn ends inheritance", topics([first, None, (2, "no entendí", [])]) == set())
check("conversations inherit only from themselves",
      r.student_topics([[first], [(1, "no entendí", [])]])[1] == set())
check("several topics", topics([(0, "claves y normalización", ["K", "N"])]) == {"K", "N"})
# signal and figures
asked, flagged = r.student_topics([[first] + [(m, "otro ejemplo", []) for m in range(1, 6)]])
check("follow-ups without a declaration give no signal", asked == {"T"} and flagged == set())
asked, flagged = r.student_topics([[first, (1, "no entendí", [])], [(0, "no entiendo las transacciones", ["T"])]])
check("one student counts once", flagged == {"T"})


def world(signal, plain):
    out = {f"s{i}": [[first, (1, "no entendí", [])]] for i in range(signal)}
    out.update({f"p{i}": [[first]] for i in range(plain)})
    return out


check("4 with a signal and 20 without: not listed", r.listed(world(4, 20)) == {})
check("12 with and 4 without: not listed", r.listed(world(12, 4)) == {})
check("6 with and 7 without: listed 13/6", r.listed(world(6, 7)) == {"T": (13, 6)})
check("popular topic without signals: not listed", r.listed(world(0, 40)) == {})

# property: removing every citation of one topic never changes another topic's students
texts = ["no entendí", "no entiendo las claves", "dame un ejemplo", "¿qué es?", "definí algo", "no me queda claro"]
rng = random.Random(7)
changed = 0
for _ in range(100_000):
    minute, turns = 0, []
    for _ in range(rng.randint(1, 6)):
        minute += rng.choice((1, 5, 30, 31))
        turns.append((minute, rng.choice(texts), rng.sample(["A", "B"], rng.randint(0, 2))))
    without = [(m, q, [t for t in cited if t != "B"]) for m, q, cited in turns]
    a = [("A" in x) for x in r.attribute(turns)]
    b = [("A" in x) for x in r.attribute(without)]
    changed += a != b
check("100,000 random conversations: one topic never moves another", changed == 0)

# hostile and long input
for text in ("", "   ", "\x00‮<script>", "no " * 700, "(" * 2000, "ñ" * 2000):
    r.declares(text), r.context_dependent(text)
check("hostile input raises nothing", True)
long_question = ("no me queda " * 200)[:2000]
start = time.perf_counter()
for _ in range(10_000):
    r.declares(long_question), r.context_dependent(long_question)
worst = time.perf_counter() - start
start = time.perf_counter()
for _ in range(10_000):
    r.declares("¿Qué diferencia hay entre clave primaria y foránea?")
typical = time.perf_counter() - start
print(f"matching 10,000 questions: typical {typical:.2f} s, worst case 2000 characters {worst:.1f} s")
print(f"\n{len(FAILED)} failed")
raise SystemExit(1 if FAILED else 0)
