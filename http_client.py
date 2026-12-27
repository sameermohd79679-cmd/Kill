import asyncio, json
import aiohttp
import config as C, proxy

_s = None

def _sess():
    global _s
    if _s is None or _s.closed:
        _s = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(limit=C.CONN_LIMIT, limit_per_host=C.PER_HOST,
                                           ttl_dns_cache=1800, enable_cleanup_closed=True),
            timeout=aiohttp.ClientTimeout(total=C.TIMEOUT_TOT, connect=9))
    return _s

def raw():
    return _sess()

class Resp:
    __slots__ = ("status", "_b")
    def __init__(s, status, b):
        s.status, s._b = status, b
    async def json(s, content_type=None):
        try: return json.loads(s._b)
        except Exception: return {}
    async def text(s): return s._b.decode("utf-8", "ignore")

async def req(method, url, tries=4, **kw):
    last = None
    for i in range(tries):
        p = proxy.pick()
        if not p and i == 0:
            await proxy.ensure()
            p = proxy.pick()
        if not p and not C.ALLOW_DIRECT:
            await asyncio.sleep(0.3)
            continue
        try:
            async with _sess().request(method, url, proxy=p, **kw) as r:
                return Resp(r.status, await r.read())
        except Exception as e:
            last = e
            if p: proxy.fail(p)
            await asyncio.sleep(0.04)
    if C.ALLOW_DIRECT and proxy.pick() is None:
        try:
            async with _sess().request(method, url, **kw) as r:
                return Resp(r.status, await r.read())
        except Exception as e:
            last = e
    raise last or RuntimeError("request failed")

async def close():
    global _s
    if _s:
        await _s.close()
        _s = None
