# Fail-closed dataset check. Prints only counts or a line number, never row text.
import json, sys
def check(path):
    n = 0
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except Exception:
                return False, "bad line %d: invalid JSON" % i
            m = o.get("messages") if isinstance(o, dict) else None
            ok = (isinstance(m, list) and len(m) == 2 and m[0].get("role") == "user" and m[1].get("role") == "assistant"
                  and all(isinstance(x.get("content"), str) and x["content"].strip() for x in m))
            if not ok:
                return False, "bad line %d: wrong structure" % i
            n += 1
    if n == 0:
        return False, "no rows"
    return True, "valid rows: %d" % n
if __name__ == "__main__":
    ok, msg = check(sys.argv[1]); print(msg); sys.exit(0 if ok else 1)
