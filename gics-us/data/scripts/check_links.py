import os, re
root = "/Users/admin/qh/aiprogram/ft-skill-hub-learn/gics-us"
bad = []
n = 0
for dp, _, fs in os.walk(root):
    for f in fs:
        if not f.endswith(".md"):
            continue
        n += 1
        p = os.path.join(dp, f)
        for m in re.finditer(r"\]\(([^)#]+?)(#[^)]*)?\)", open(p, encoding="utf-8").read()):
            t = m.group(1).strip()
            if t.startswith("http") or t.startswith("mailto"):
                continue
            q = os.path.normpath(os.path.join(dp, t))
            if not os.path.exists(q):
                bad.append((os.path.relpath(p, root), t))
print("md files:", n, "broken links:", len(bad))
for a, b in bad:
    print("  ", a, "->", b)
