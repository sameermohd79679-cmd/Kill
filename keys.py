import random, time
import config as C

KEYS: list[dict] = []
SEEN: set[str] = set()

def alive(): return [k for k in KEYS if k["alive"] and k["fails"] < 3]
def mask(k): return k[:11] + "…" + k[-4:] if len(k) > 20 else k

def add(key):
    if key in SEEN: return False
    SEEN.add(key)
    KEYS.append({"key": key, "alive": True, "fails": 0, "ts": int(time.time())})
    return True

def wipe(keep=0):
    if keep <= 0: KEYS.clear(); return
    best = sorted(KEYS, key=lambda k: k["fails"])[:keep]
    KEYS.clear(); KEYS.extend(best)

def prune():
    for k in KEYS:
        if k["fails"] >= 3: k["alive"] = False
    if len(KEYS) > C.POOL_CAP:
        for k in [k for k in KEYS if not k["alive"]]: KEYS.remove(k)
    if len(KEYS) > C.POOL_CAP: del KEYS[:-C.POOL_CAP]

def pick(exclude=None):
    pool = [k for k in alive() if not exclude or k["key"] not in exclude]
    if not pool: return None
    pool.sort(key=lambda k: k["fails"])
    return random.choice(pool[:max(1, len(pool)//2)])["key"]

def bump(key, hard=True):
    for k in KEYS:
        if k["key"] == key:
            if hard: k["fails"] += 1
            else: k["fails"] = max(0, k["fails"]-1)