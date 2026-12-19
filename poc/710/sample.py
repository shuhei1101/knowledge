import random, sys, re
log, n = sys.argv[1], 50
rows = [l.rstrip("\n") for l in open(log, encoding="utf-8") if re.match(r"^[^ ]+:\d+: ", l) and ".mjs" in l]
rows.sort()
print("total", len(rows))
for i, r in enumerate(random.Random(687).sample(rows, n), 1):
    path, line = r.split(":")[0], int(r.split(":")[1])
    text = open(path, encoding="utf-8").read().splitlines()[line - 1].strip()
    print(f"{i:02d} {path}:{line} | {text[:160]}")
