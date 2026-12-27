import asyncio
from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
import config as C, keys, storage, proxy
from harvest import harvest, ensure, validate_deep

router = Router()
E = C.EMOJI

def adm(fn):
    async def w(m: Message, *a, **k):
        if not storage.is_admin(m.from_user.id):
            return await m.answer(f'{E["lock"]} Admin only')
        return await fn(m, *a, **k)
    return w

def target(m, arg):
    if m.reply_to_message: return m.reply_to_message.from_user.id, None
    arg = (arg or "").strip()
    if not arg: return None, None
    if arg.lstrip("@").isdigit(): return int(arg.lstrip("@")), None
    return storage.resolve(arg), arg.lstrip("@").lower()

@router.message(Command("code"))
@adm
async def h_code(m: Message, cmd: CommandObject):
    arg = (cmd.args or "").strip()
    if not arg: return await m.answer(f'{E["gift"]} /code 24 | /code @user')
    if not arg.lstrip("@").isdigit():
        uid = storage.resolve(arg)
        if not uid: return await m.answer(f'{E["no"]} User must /start first')
        storage.UNLIMITED.add(uid)
        return await m.answer(f'{E["inf"]} @{arg.lstrip("@")} unlimited')
    n = max(1, min(1000, int(arg)))
    code = storage.new_code(n)
    await m.answer(f'{E["gift"]} Code\n{E["credit"]} {n}\n<code>/redeem {code}</code>')

@router.message(Command("fill"))
@adm
async def h_fill(m: Message):
    x = await m.answer(f'{E["harvest"]} Harvesting...')
    n = await harvest(90, deep=True)
    await x.edit_text(f'{E["ok"]} +{n}\n{E["key"]} Alive {len(keys.alive())}/{storage.MIN_KEYS}')

@router.message(Command("reval"))
@adm
async def h_reval(m: Message):
    x = await m.answer(f'{E["check"]} Revalidating...')
    pool = [k for k in keys.KEYS if k["alive"]]
    res = await asyncio.gather(*(validate_deep(k["key"]) for k in pool)) if pool else []
    drop = 0
    for k, ok in zip(pool, res):
        if not ok: k["alive"] = False; drop += 1
    keys.prune()
    await x.edit_text(f'{E["check"]} {drop} dropped\n{E["key"]} Alive {len(keys.alive())}')

@router.message(Command("revoke"))
@adm
async def h_revoke(m: Message, cmd: CommandObject):
    arg = (cmd.args or "").strip()
    if arg:
        uid = int(arg) if arg.isdigit() else storage.resolve(arg)
        if not uid: return await m.answer(f'{E["no"]} Not found')
        for s in (storage.ALLOWED, storage.UNLIMITED, storage.BLOCKED): s.discard(uid)
        return await m.answer(f'{E["revoke"]} {uid} reset')
    x = await m.answer(f'{E["revoke"]} Flushing pool (keep 1)...')
    keys.wipe(keep=C.KEEP_KEYS)
    n = await harvest(130, deep=True)
    await x.edit_text(f'{E["fresh"]} +{n} new\n{E["key"]} Alive {len(keys.alive())}/{storage.MIN_KEYS}')

@router.message(Command("proxy"))
@adm
async def h_proxy(m: Message):
    await m.answer(f'{E["proxy"]} {proxy.show()}\nPool {len(proxy.POOL)} ({len(proxy.healthy())} ok)\n'
                   f'{E["net"]} strict')

@router.message(Command("iprotate"))
@adm
async def h_iprotate(m: Message):
    x = await m.answer(f'{E["reload"]} Rotating...')
    n = await proxy.force_rotate()
    await x.edit_text(f'{E["net"]} {proxy.show()}\n{E["ok"]} +{n}')

@router.message(Command("min"))
@adm
async def h_min(m: Message, cmd: CommandObject):
    try: storage.MIN_KEYS = max(3, min(200, int(cmd.args)))
    except Exception: return await m.answer(f'{E["warn"]} /min 25')
    await m.answer(f'{E["pool"]} {storage.MIN_KEYS}')
    if len(keys.alive()) < storage.MIN_KEYS: asyncio.create_task(ensure(storage.MIN_KEYS))

@router.message(Command("amt"))
@adm
async def h_amt(m: Message, cmd: CommandObject):
    try:
        a = round(float(cmd.args.replace("$","")) * 100); assert 50 <= a <= 50000
    except Exception: return await m.answer(f'{E["warn"]} /amt 1')
    storage.KILL_AMOUNT = a
    await m.answer(f'{E["money"]} ${a/100:.2f}')

@router.message(Command("mode"))
@adm
async def h_mode(m: Message, cmd: CommandObject):
    v = (cmd.args or "").strip().lower()
    if v not in ("open","closed"): return await m.answer(f'{E["mode"]} open | closed')
    storage.MODE = v
    await m.answer(f'{E["mode"]} {v}')

@router.message(Command("allow"))
@adm
async def h_allow(m: Message, cmd: CommandObject):
    uid, name = target(m, cmd.args)
    if not uid: return await m.answer(f'{E["warn"]} /allow @user | 123')
    storage.ALLOWED.add(uid); storage.BLOCKED.discard(uid)
    if name: storage.BLOCKED_NAMES.discard(name)
    await m.answer(f'{E["allow"]} {uid}')

@router.message(Command("block"))
@adm
async def h_block(m: Message, cmd: CommandObject):
    uid, name = target(m, cmd.args)
    if not uid and not name: return await m.answer(f'{E["warn"]} /block @user | 123')
    if uid:
        storage.BLOCKED.add(uid)
        storage.UNLIMITED.discard(uid)
        storage.ALLOWED.discard(uid)
    if name: storage.BLOCKED_NAMES.add(name)
    await m.answer(f'{E["block"]} {"@"+name if name else uid}')
    if uid:
        try: await m.bot.send_message(uid, f'{E["block"]} You are blocked')
        except Exception: pass

@router.message(Command("unblock"))
@adm
async def h_unblock(m: Message, cmd: CommandObject):
    uid, name = target(m, cmd.args)
    if uid: storage.BLOCKED.discard(uid)
    if name: storage.BLOCKED_NAMES.discard(name)
    await m.answer(f'{E["unblock"]} {"@"+name if name else uid}')

@router.message(Command("blocked"))
@adm
async def h_blocked(m: Message):
    if not storage.BLOCKED and not storage.BLOCKED_NAMES:
        return await m.answer(f'{E["ok"]} None')
    out = [f'{E["block"]} Blocked']
    for u in list(storage.BLOCKED)[:50]: out.append(f'• <code>{u}</code>')
    for n in list(storage.BLOCKED_NAMES)[:50]: out.append(f'• @{n}')
    await m.answer("\n".join(out))

@router.message(Command("credit"))
@adm
async def h_credit(m: Message, cmd: CommandObject):
    parts = (cmd.args or "").split()
    if len(parts) < 2: return await m.answer(f'{E["warn"]} /credit @user 100')
    uid = int(parts[0]) if parts[0].isdigit() else storage.resolve(parts[0])
    if not uid: return await m.answer(f'{E["no"]} Not found')
    try: n = int(parts[1])
    except Exception: return await m.answer(f'{E["warn"]} /credit @user 100')
    p = storage.prof(uid); p.credits = max(0, p.credits + n)
    await m.answer(f'{E["credit"]} {uid} → {p.credits}')

@router.message(Command("unlimited"))
@adm
async def h_unlimited(m: Message, cmd: CommandObject):
    uid, name = target(m, cmd.args)
    if not uid: return await m.answer(f'{E["warn"]} /unlimited @user')
    if uid in storage.UNLIMITED:
        storage.UNLIMITED.discard(uid)
        return await m.answer(f'{E["no"]} @{name or uid} normal')
    storage.UNLIMITED.add(uid)
    await m.answer(f'{E["inf"]} @{name or uid} unlimited')

@router.message(Command("user"))
@adm
async def h_user(m: Message, cmd: CommandObject):
    uid, _ = target(m, cmd.args)
    if not uid: return await m.answer(f'{E["warn"]} /user @name | 123')
    p = storage.PROFILES.get(uid)
    if not p: return await m.answer(f'{E["no"]} No data')
    tag = f'{E["inf"]} unlimited' if uid in storage.UNLIMITED else f'{E["credit"]} {p.credits}'
    await m.answer(f'{E["user"]} <code>{uid}</code> @{p.username or "—"}\n{tag}\n'
                   f'{E["memory"]} {len(p.killed)}\n{E["stats"]} {p.stats["checked"]}')

@router.message(Command("health"))
@adm
async def h_health(m: Message):
    import webserver, antisleep
    await m.answer(f'{E["health"]} OK\n{E["port"]} {webserver.STATE.get("port")}\n'
                   f'{E["proxy"]} {proxy.show()}\n{E["key"]} {len(keys.alive())}/{storage.MIN_KEYS}\n'
                   f'{E["net"]} {len(proxy.healthy())} proxies\n{E["sleep"]} {antisleep.STATE["pings"]} pings\n'
                   f'{E["up"]} {storage.uptime()}')

@router.message(Command("broadcast"))
@adm
async def h_broadcast(m: Message, cmd: CommandObject):
    if not cmd.args: return await m.answer(f'{E["warn"]} /broadcast text')
    ok = bad = 0
    for uid in list(storage.PROFILES):
        try: await m.bot.send_message(uid, f'{E["broadcast"]} {cmd.args}'); ok += 1
        except Exception: bad += 1
        await asyncio.sleep(0.05)
    await m.answer(f'{E["ok"]} {ok} sent / {bad} fail')
