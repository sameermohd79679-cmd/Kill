import random, string, time
import config as C

E = C.EMOJI

class Profile:
    __slots__ = ("uid","name","username","killed","stats","credits",
                 "verified","last","weekly")
    def __init__(s, uid, name="", username=""):
        s.uid=uid; s.name=name; s.username=username
        s.killed=set(); s.verified=False; s.credits=0; s.last=0.0; s.weekly=""
        s.stats={"checked":0,"live":0,"dead":0,"killed":0,"already":0,"ms":0,"n":0}
    def remember(s, pan):
        s.killed.add(pan)
        if len(s.killed) > C.KILLED_CAP: s.killed = set(list(s.killed)[-C.KILLED_CAP:])

PROFILES: dict[int, Profile] = {}
BLOCKED: set[int] = set()
BLOCKED_NAMES: set[str] = set()
UNLIMITED: set[int] = set()
NAMES: dict[str, int] = {}
CODES: dict[str, int] = {}
MIN_KEYS = C.MIN_KEYS
KILL_AMOUNT = C.KILL_AMOUNT
MODE = "open"
START = time.time()

def prof(uid, name="", username=""):
    if uid not in PROFILES: PROFILES[uid] = Profile(uid, name, username)
    p = PROFILES[uid]
    if name: p.name = name
    if username:
        p.username = username
        NAMES[username.lower()] = uid
    return p

def touch(u):
    p = prof(u.id, u.first_name or "", u.username or "")
    p.last = time.time()
    return p

def is_admin(u): return u in C.ADMIN_IDS

def gate(u, username=""):
    if u in BLOCKED or (username and username.lower() in BLOCKED_NAMES):
        return f"{E['block']} You are blocked"
    if MODE == "closed" and not is_admin(u):
        return f"{E['lock']} Bot is closed. Ask admin for access"
    return None

def balance(u):
    if u in UNLIMITED: return 999999
    p = PROFILES.get(u)
    return p.credits if p else 0

def take(u, cost):
    if u in UNLIMITED: return True
    p = PROFILES.get(u)
    if not p or p.credits < cost: return False
    p.credits -= cost
    return True

def resolve(name):
    return NAMES.get(name.lower().lstrip("@"))

def new_code(n):
    while True:
        c = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        if c not in CODES:
            CODES[c] = n
            return c

def uptime():
    s = int(time.time() - START)
    return f"{s//3600}h {(s%3600)//60}m {s%60}s"