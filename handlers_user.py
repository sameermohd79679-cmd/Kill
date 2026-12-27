import asyncio, time
from aiogram import Router
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import Message, BufferedInputFile
import config as C, keys, storage, proxy, antisleep
from cards import parse_many, expired
from report import report, flat, binfo, split, Feed, utc
from stripe_api import charge

router = Router()
E = C.EMOJI
ASK_CHK = f'{E["card"]} <b>Send your card</b>'
ASK_FUK = f'{E["killed"]} <b>Send card to kill</b>'

def head(t):
    return (f'{E["top"]}\n{E["owner"]} <a href="https://t.me/{C.OWNER}">@{C.OWNER}</a>\n'
            f'{E["sep"]}\n{t}')

async def verify_gate(m: Message) -> bool:
    p = storage.prof(m.from_user.id)
    if p.verified or not C.GROUP_ID: return False
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔗 Join group", url=C.GROUP_LINK or "https://t.me")],
        [InlineKeyboardButton(text="☑️ Verify", callback_data="verify")]])
    await m.answer(f'{E["join"]} <b>Join group first, then verify</b>\n'
                   f'{E["credit"]} +{C.VERIFY_BONUS} credits on verify', reply_markup=kb)
    return True

@router.message(CommandStart())
async def h_start(m: Message):
    antisleep.touch()
    p = storage.touch(m.from_user)
    g = storage.gate(m.from_user.id, m.from_user.username or "")
    if g: return await m.answer(g)
    if await verify_gate(m): return
    await m.answer(head(
        f'{E["bot"]} <b>Card Checker</b>\n\n'
        f'{E["live"]} /chk — check card\n'
        f'{E["killed"]} /fuk — kill card\n'
        f'{E["redeem"]} /redeem CODE\n\n'
        f'{E["credit"]} Balance: <b>{storage.balance(m.from_user.id)}</b>\n'
        f'{E["memory"]} Killed: <b>{len(p.killed)}</b>\n'
        f'{E["key"]} Pool: <b>{len(keys.alive())}</b>/{storage.MIN_KEYS}\n'
        f'{E["proxy"]} IP: {proxy.show()}\n\n'
        f'{E["admin"]} /me /stats /keys /ping /id'))

@router.message(Command("verify"))
async def h_verify(m: Message):
    antisleep.touch()
    p = storage.touch(m.from_user)
    if p.verified: return await m.answer(f'{E["ok"]} Already verified')
    if not C.GROUP_ID: return await m.answer(f'{E["warn"]} Group not set')
    try:
        mem = await m.bot.get_chat_member(C.GROUP_ID, m.from_user.id)
        ok = mem.status in ("member", "administrator", "creator")
    except Exception: ok = False
    if not ok: return await m.answer(f'{E["no"]} You are not in the group')
    p.verified = True
    p.credits += C.VERIFY_BONUS
    await m.answer(f'{E["verify"]} Verified\n{E["credit"]} +{C.VERIFY_BONUS}\n'
                   f'{E["money"]} Balance: {storage.balance(m.from_user.id)}')

@router.message(Command("redeem"))
async def h_redeem(m: Message, cmd: CommandObject):
    antisleep.touch()
    p = storage.touch(m.from_user)
    g = storage.gate(m.from_user.id, m.from_user.username or "")
    if g: return await m.answer(g)
    if await verify_gate(m): return
    code = (cmd.args or "").strip().upper()
    if not code: return await m.answer(f'{E["gift"]} /redeem CODE')
    n = storage.CODES.pop(code, None)
    if n is None: return await m.answer(f'{E["no"]} Invalid or used code')
    p.credits += n
    await m.answer(f'{E["redeem"]} Redeemed\n{E["credit"]} +{n}\n'
                   f'{E["money"]} Balance: {p.credits}')

@router.message(Command("id"))
async def h_id(m: Message):
    storage.touch(m.from_user)
    await m.answer(f'{E["id"]} <code>{m.from_user.id}</code>\n'
                   f'{E["user"]} @{m.from_user.username or "—"}\n'
                   f'{E["credit"]} {storage.balance(m.from_user.id)}')

@router.message(Command("me"))
async def h_me(m: Message):
    antisleep.touch()
    p = storage.touch(m.from_user)
    g = storage.gate(m.from_user.id, m.from_user.username or "")
    if g: return await m.answer(g)
    s = p.stats
    avg = int(s["ms"]/s["n"]) if s["n"] else 0
    await m.answer(head(
        f'{E["user"]} <b>Your data</b>\n{E["credit"]} {storage.balance(p.uid)}\n'
        f'{E["memory"]} Killed: {len(p.killed)}\n{E["stats"]} Checked: {s["checked"]}\n'
        f'{E["live"]} Live: {s["live"]}\n{E["dead"]} Dead: {s["dead"]}\n'
        f'{E["already"]} Already: {s["already"]}\n{E["killed"]} Killed: {s["killed"]}\n'
        f'{E["speed"]} Avg: {avg} ms\n{E["clock"]} {utc()}'))

@router.message(Command("stats"))
async def h_stats(m: Message):
    storage.touch(m.from_user)
    if not storage.is_admin(m.from_user.id): return await h_me(m)
    await m.answer(head(
        f'{E["stats"]} <b>Global</b>\n{E["user"]} Users: {len(storage.PROFILES)}\n'
        f'{E["block"]} Blocked: {len(storage.BLOCKED)+len(storage.BLOCKED_NAMES)}\n'
        f'{E["inf"]} Unlimited: {len(storage.UNLIMITED)}\n'
        f'{E["gift"]} Codes: {len(storage.CODES)}\n'
        f'{E["key"]} Pool: {len(keys.alive())}/{storage.MIN_KEYS}\n'
        f'{E["proxy"]} {proxy.show()}\n{E["health"]} {storage.uptime()}'))

@router.message(Command("keys"))
async def h_keys(m: Message):
    storage.touch(m.from_user)
    g = storage.gate(m.from_user.id, m.from_user.username or "")
    if g: return await m.answer(g)
    if not storage.is_admin(m.from_user.id):
        return await m.answer(f'{E["key"]} Alive: {len(keys.alive())}/{storage.MIN_KEYS}\n'
                              f'{E["memory"]} Your killed: {len(storage.prof(m.from_user.id).killed)}')
    if not keys.KEYS: return await m.answer(f'{E["key"]} Empty — /fill')
    lines = [f'{E["key"]} <b>POOL</b> — {len(keys.KEYS)} total, {len(keys.alive())} alive\n']
    for i, k in enumerate(keys.KEYS, 1):
        st = "🟢" if (k["alive"] and k["fails"] < 3) else "🔴"
        lines.append(f'{st} <code>{i}. {keys.mask(k["key"])}</code> f{k["fails"]}')
    for part in split("\n".join(lines)):
        await m.answer(part)

@router.message(Command("ping"))
async def h_ping(m: Message):
    t = time.perf_counter()
    x = await m.answer(f'{E["ping"]}')
    await x.edit_text(f'{E["ping"]} <b>{int((time.perf_counter()-t)*1000)} ms</b>\n'
                      f'{E["key"]} {len(keys.alive())}\n{E["health"]} {storage.uptime()}\n'
                      f'{E["clock"]} {utc()}')

@router.message(Command("chk", "chl", "fuk", "kill"))
async def h_check(m: Message, cmd: CommandObject):
    antisleep.touch()
    p = storage.touch(m.from_user)
    g = storage.gate(m.from_user.id, m.from_user.username or "")
    if g: return await m.answer(g)
    if await verify_gate(m): return

    mode = "chk" if cmd.command in ("chk","chl") else "fuk"
    cost = C.CHK_COST if mode == "chk" else C.FUK_COST
    amount = C.CHK_AMOUNT if mode == "chk" else storage.KILL_AMOUNT

    raw = cmd.args or ""
    force = False
    if raw.lower().startswith("force "):
        force = True; raw = raw[6:].strip()
    if not raw and m.reply_to_message:
        rt = m.reply_to_message
        if rt.document:
            try: raw = (await m.bot.download(rt.document)).read().decode("utf-8","ignore")
            except Exception: raw = ""
        elif rt.text: raw = rt.text

    if not raw.strip():
        return await m.answer(f'{ASK_CHK if mode=="chk" else ASK_FUK}\n\n'
                              f'{E["credit"]} {cost} • Balance {storage.balance(p.uid)}')

    cards = parse_many(raw, C.MAX_CARDS)
    if not cards:
        return await m.answer(f'{E["no"]} No valid card\n\n{ASK_CHK if mode=="chk" else ASK_FUK}')

    need = cost * len(cards)
    if storage.balance(p.uid) < need:
        return await m.answer(f'{E["credit"]} Need {need}, have {storage.balance(p.uid)}')

    if not keys.alive():
        w = await m.answer(f'{E["wait"]} Preparing...')
        from harvest import ensure
        await ensure(3)
        try: await w.delete()
        except Exception: pass

    if len(cards) == 1:
        c = cards[0]
        storage.take(p.uid, cost)
        if expired(c):
            r = {"status":"EXPIRED","msg":"Card expired","key":"-","ms":0}
            return await m.answer(report(c, r, amount, await binfo(c)))
        r, info = await asyncio.gather(charge(p, c, mode, amount, force), binfo(c))
        s = p.stats; s["checked"] += 1
        if r["status"] in ("LIVE","KILLED"): s["live"] += 1
        if r["status"] == "DEAD": s["dead"] += 1
        if r["status"] == "KILLED": s["killed"] += 1
        return await m.answer(report(c, r, amount, info), disable_web_page_preview=True)

    for _ in range(len(cards)): storage.take(p.uid, cost)

    total = len(cards)
    res = [None]*total
    done = 0
    use_file = total > C.FILE_ABOVE
    feed = Feed(await m.answer(f'{E["start"]} {total} cards...'), total) if total <= C.STREAM_BELOW else None
    prog = None if feed else await m.answer(f'{E["start"]} {total} cards queued...')

    q: asyncio.Queue = asyncio.Queue()
    for i, c in enumerate(cards): q.put_nowait((i, c))

    async def worker():
        nonlocal done
        while True:
            try: i, c = q.get_nowait()
            except asyncio.QueueEmpty: return
            if expired(c):
                r, info = {"status":"EXPIRED","msg":"expired","key":"-","ms":0}, ""
            else:
                r, info = await charge(p, c, mode, amount, force), await binfo(c)
            res[i] = (r, info); done += 1
            if feed:
                feed.add(r["status"]); await feed.push(report(c, r, amount, info))
            elif prog and (done % 100 == 0 or done == total):
                try: await prog.edit_text(f'{E["speed"]} {done}/{total}')
                except Exception: pass

    await asyncio.gather(*(worker() for _ in range(min(C.WORKERS, total))))

    cnt = {}
    for r, _ in res:
        if r: cnt[r["status"]] = cnt.get(r["status"],0)+1
    s = p.stats; s["checked"] += total
    s["live"] += cnt.get("LIVE",0)+cnt.get("KILLED",0)
    s["dead"] += cnt.get("DEAD",0)+cnt.get("EXPIRED",0)
    s["killed"] += cnt.get("KILLED",0)
    s["already"] += cnt.get("ALREADY",0)

    summary = (f'{E["stats"]} <b>RESULT</b> — {total}\n'
               f'{E["live"]} {cnt.get("LIVE",0)+cnt.get("KILLED",0)}  '
               f'{E["dead"]} {cnt.get("DEAD",0)}  {E["already"]} {cnt.get("ALREADY",0)}  '
               f'{E["otp"]} {cnt.get("OTP",0)}  {E["expired"]} {cnt.get("EXPIRED",0)}  '
               f'{E["error"]} {cnt.get("ERROR",0)}\n{E["killed"]} {cnt.get("KILLED",0)} '
               f'| {E["clock"]} {utc()}')

    if feed:
        await feed.close(); return
    if prog:
        try: await prog.delete()
        except Exception: pass

    if use_file:
        body = "\n".join(flat(c, r) for c, (r, _) in zip(cards, res) if r)
        doc = BufferedInputFile(body.encode(), filename=f"results_{int(time.time())}.txt")
        return await m.answer_document(doc, caption=summary)

    body = head(summary) + f'\n{E["bottom"]}\n\n' + "\n\n".join(
        report(c, r, amount, i) for c, (r, i) in zip(cards, res) if r)
    for part in split(body):
        await m.answer(part, disable_web_page_preview=True)