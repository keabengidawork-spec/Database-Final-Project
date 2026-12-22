"""Print query results as a plain table."""


def show(rows):
    if not rows:
        print("(no rows)")
        return
    cols = list(rows[0])
    text = [["-" if r[c] is None else str(r[c]) for c in cols] for r in rows]
    width = [max(len(c), *(len(t[i]) for t in text)) for i, c in enumerate(cols)]
    for line in [cols, ["-" * w for w in width], *text]:
        print("  ".join(v.ljust(w) for v, w in zip(line, width)))
    print(f"({len(rows)} rows)")
