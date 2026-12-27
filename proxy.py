import asyncio, logging, os, random, re, time
import aiohttp
import config as C

log = logging.getLogger("proxy")
POOL: list[dict] = []
_lock = asyncio.Lock()
CURRENT = {"url": None, "ip": None, "city": None, "cc": None}
DEAD_SRC: dict[str, float] = {}

SOURCES = [
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&country=us,gb,ca&timeout=10000",
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=https&country=us,gb,ca&timeout=10000",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
    "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "https://raw.githubusercontent.com/zevtyardt/proxy-list/main/http.txt",
    "https://raw.githubusercontent.com/proxy4parsing/proxy-list/main/http.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/proxies.txt",
]
GEO_OK = {"US", "GB", "CA"}
IPPORT = re.compile(r"(\d{1,3}(?:\.\d{1,3}){3}):(\d{2,5})")

def env_proxy() -> str | None:
    val = (os.getenv("TELEGRAM_PROXY") or "").strip()
    return val or None

def healthy():
    return [p for p in POOL if p["fails"] < 2]

def pick():
    if env_proxy():
        return env_proxy()
    pool = healthy()
    if not pool:
        return None
    p = random.choice(pool)
    CURRENT.update(url=p["url"], ip=p["ip"], city=p["city"], cc=p["cc"])
    return p["url"]

def stable():
    if env_proxy():
        return env_proxy()
    pool = healthy()
    if not pool:
        return None
    p = random.choice(pool)
    CURRENT.update(url=p["url"], ip=p["ip"], city=p["city"], cc=p["cc"])
    return p["url"]

def fail(url):
    if not url:
        return
    for p in list(POOL):
        if p["url"] == url:
            p["fails"] += 1
            if p["fails"] >= 2 and p in POOL:
                POOL.remove(p)

def show():
    if env_proxy():
        return f"ENV • {env_proxy()}"
    if not CURRENT["ip"]:
        return "—"
    return f'{CURRENT["ip"]} • {CURRENT["city"]}, {CURRENT["cc"]}'

async def _fetch(sess, url):
    try:
        async with sess.get(url, timeout=18) as r:
            if r.status != 200:
                DEAD_SRC[url] = time.time() + 3600
                return set()
            return set(IPPORT.findall(await r.text()))
    except Exception:
        DEAD_SRC[url] = time.time() + 1800
        return set()

async def _check(sess, ip, port):
    url = f"http://{ip}:{port}"
    try:
        async with sess.get("http://ip-api.com/json", proxy=url, timeout=8) as r:
            if r.status != 200:
                return None
            j = await r.json(content_type=None)
    except Exception:
        return None
    if j.get("countryCode") not in GEO_OK:
        return None
    return {
        "url": url, "ip": ip, "port": port,
        "cc": j.get("countryCode"), "city": j.get("city") or "?",
        "fails": 0, "ts": time.time(),
    }

async def refill(limit=90):
    async with _lock:
        have = {p["url"] for p in POOL}
        srcs = [u for u in SOURCES if time.time() > DEAD_SRC.get(u, 0)]
        random.shuffle(srcs)
        raw = set()
        async with aiohttp.ClientSession() as s:
            for r in await asyncio.gather(*(_fetch(s, u) for u in srcs[:8])):
                raw |= r
            cand = [f"{i}:{p}" for i, p in raw if f"http://{i}:{p}" not in have]
            random.shuffle(cand)
            cand = cand[:limit]
            got = await asyncio.gather(*(_check(s, *x.split(":")) for x in cand))
        add = 0
        for p in got:
            if p and p["url"] not in have:
                POOL.append(p)
                add += 1
        if len(POOL) > C.PROXY_CAP:
            POOL[:] = POOL[:C.PROXY_CAP]
        log.info("proxy +%d/%d pool=%d", add, len(cand), len(POOL))
        return add

async def ensure():
    if env_proxy():
        return 1
    for _ in range(3):
        if healthy():
            return len(healthy())
        await refill(100)
    return len(healthy())

async def health_loop():
    while True:
        await asyncio.sleep(C.PROXY_HEALTH + random.randint(0, 90))
        try:
            pool = list(POOL)
            if pool:
                async with aiohttp.ClientSession() as s:
                    got = await asyncio.gather(*(_check(s, p["ip"], p["port"]) for p in pool))
                for old, new in zip(pool, got):
                    if new is None:
                        old["fails"] += 1
                        if old["fails"] >= 2 and old in POOL:
                            POOL.remove(old)
                    else:
                        old["fails"] = 0
            if not env_proxy() and len(healthy()) < C.PROXY_MIN:
                await refill(100)
        except Exception as e:
            log.warning("proxy health: %s", e)

async def rotate_loop(on_rotate=None):
    while True:
        await asyncio.sleep(C.PROXY_ROTATE + random.randint(0, 600))
        try:
            log.info("weekly rotate")
            POOL.clear()
            CURRENT.update(url=None, ip=None, city=None, cc=None)
            await refill(140)
            if on_rotate:
                try:
                    await on_rotate()
                except Exception as e:
                    log.warning("rotate cb: %s", e)
        except Exception as e:
            log.warning("rotate: %s", e)

async def force_rotate():
    POOL.clear()
    CURRENT.update(url=None, ip=None, city=None, cc=None)
    return await refill(140)
