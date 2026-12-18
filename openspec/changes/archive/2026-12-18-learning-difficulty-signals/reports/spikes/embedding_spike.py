"""Can the local embedder tell a reformulated doubt from another question on the same topic?

Fictitious Spanish pairs written by one author (the assistant): it shows feasibility and failure
modes, not accuracy. Runs with no network and no database.
"""

import math
import re
import statistics
import time
import unicodedata

from app.rag.embedder import LocalEmbedder

# (question, the same doubt said otherwise)
SAME = [
    ("¿Qué es la tercera forma normal?", "No entiendo qué significa que una tabla esté en 3FN"),
    ("¿Qué es la tercera forma normal?", "Explicame de nuevo la tercera forma normal"),
    ("¿Para qué sirve una clave foránea?", "¿Cuál es la utilidad de las foreign keys?"),
    ("¿Cómo funciona el bloqueo en dos fases?", "No me queda claro el 2PL, ¿cómo es?"),
    ("¿Qué significa que una transacción sea atómica?", "¿Me explicás la atomicidad de otra forma?"),
    ("¿Cómo calculo la máscara de subred?", "No me sale sacar la máscara de una red"),
    ("¿Qué es el saludo de tres vías de TCP?", "¿Cómo se establece una conexión TCP?"),
    ("¿Qué es una dependencia transitiva?", "Sigo sin entender las dependencias transitivas"),
    ("¿Qué diferencia hay entre commit y rollback?", "¿Cuándo uso commit y cuándo rollback?"),
    ("¿Qué es un deadlock?", "¿Podés darme un ejemplo de interbloqueo?"),
    ("¿Qué es el modelo OSI?", "No entendí lo de las capas OSI"),
    ("¿Cómo funciona un índice B-tree?", "Explicame más simple los árboles B"),
]
# Two different questions of the same topic: normal curiosity, not a reformulation
SAME_TOPIC = [
    ("¿Qué es la tercera forma normal?", "¿Cuál es la diferencia entre la segunda forma normal y BCNF?"),
    ("¿Qué es la tercera forma normal?", "¿Cuándo conviene desnormalizar una base?"),
    ("¿Para qué sirve una clave foránea?", "¿Puede una clave foránea ser nula?"),
    ("¿Cómo funciona el bloqueo en dos fases?", "¿Qué niveles de aislamiento existen?"),
    ("¿Qué significa que una transacción sea atómica?", "¿Cómo se logra la durabilidad?"),
    ("¿Cómo calculo la máscara de subred?", "¿Cuántos hosts entran en una red /26?"),
    ("¿Qué es el saludo de tres vías de TCP?", "¿Cómo controla TCP la congestión?"),
    ("¿Qué es una dependencia transitiva?", "¿Qué es una dependencia funcional parcial?"),
    ("¿Qué diferencia hay entre commit y rollback?", "¿Qué es un savepoint?"),
    ("¿Qué es un deadlock?", "¿Qué es una lectura sucia?"),
    ("¿Qué es el modelo OSI?", "¿En qué capa trabaja un router?"),
    ("¿Cómo funciona un índice B-tree?", "¿Cuándo es mejor un índice hash?"),
]
# Follow-ups that depend on the conversation
FOLLOW_UPS = [
    ("¿Qué es la tercera forma normal?", "No entendí, ¿me das un ejemplo?"),
    ("¿Cómo funciona el bloqueo en dos fases?", "¿Y por qué?"),
    ("¿Cómo calculo la máscara de subred?", "Explicalo más fácil"),
    ("¿Qué es el saludo de tres vías de TCP?", "¿Y el segundo paso qué hace?"),
]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b)) / (
        math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    )


def words(text):
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(ch for ch in plain if not unicodedata.combining(ch))
    stop = {"que", "es", "la", "el", "de", "un", "una", "y", "en", "como", "me", "no", "se", "los",
            "las", "para", "por", "lo", "a", "o", "mas"}
    return {w for w in re.findall(r"[a-z0-9]+", plain) if w not in stop}


def jaccard(a, b):
    left, right = words(a), words(b)
    return len(left & right) / len(left | right) if left | right else 0.0


embedder = LocalEmbedder.load(__import__("pathlib").Path("/opt/models/paraphrase-multilingual-MiniLM-L12-v2"), threads=2, batch_size=32)
groups = {"same doubt": SAME, "same topic": SAME_TOPIC, "follow-up": FOLLOW_UPS}
groups["other topic"] = [(SAME[i][0], SAME[(i + 5) % len(SAME)][0]) for i in range(2, len(SAME))]
scores = {}
for name, pairs in groups.items():
    flat = [text for pair in pairs for text in pair]
    vectors = embedder.embed(flat)
    sims = [cosine(vectors[2 * i], vectors[2 * i + 1]) for i in range(len(pairs))]
    scores[name] = sims
    lex = [jaccard(*pair) for pair in pairs]
    print(f"{name:12} n={len(pairs):2} cosine min={min(sims):.2f} median={statistics.median(sims):.2f} "
          f"max={max(sims):.2f} | word overlap median={statistics.median(lex):.2f}")

print("\nthreshold | same doubt caught | other same-topic questions wrongly caught")
for threshold in (0.45, 0.55, 0.65, 0.75, 0.85):
    caught = sum(s >= threshold for s in scores["same doubt"])
    wrong = sum(s >= threshold for s in scores["same topic"])
    print(f"  {threshold:.2f}    | {caught:2}/{len(SAME)} | {wrong:2}/{len(SAME_TOPIC)}")

# Cost of recomputing on read
sample = [pair[i % 2] for i in range(1000) for pair in [SAME[i % len(SAME)]]]
for size in (200, 1000):
    start = time.monotonic()
    for offset in range(0, size, 32):
        embedder.embed(sample[offset:offset + 32])
    print(f"embed {size} questions in batches of 32: {time.monotonic() - start:.1f} s")
