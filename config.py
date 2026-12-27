import os

BOT_TOKEN  = os.getenv("BOT_TOKEN", "")
ADMIN_IDS  = {int(x) for x in os.getenv("ADMIN_ID", "").replace(" ", "").split(",") if x.strip().isdigit()}
GROUP_LINK = os.getenv("GROUP_LINK", "").strip()
OWNER      = os.getenv("OWNER", "Samx4444")
GROUP_ID   = ("@" + GROUP_LINK.rstrip("/").split("/")[-1]) if "t.me/" in GROUP_LINK else GROUP_LINK

WORKERS      = int(os.getenv("WORKERS", "80"))
MAX_CARDS    = int(os.getenv("MAX_CARDS", "1000"))
FILE_ABOVE   = int(os.getenv("FILE_ABOVE", "150"))
STREAM_BELOW = int(os.getenv("STREAM_BELOW", "150"))
HEDGE_MS     = int(os.getenv("HEDGE_MS", "170"))
KILL_TRIES   = int(os.getenv("KILL_TRIES", "8"))
CHK_TRIES    = int(os.getenv("CHK_TRIES", "4"))
SEND_GAP     = float(os.getenv("SEND_GAP", "0.03"))
CONN_LIMIT   = int(os.getenv("CONN_LIMIT", "600"))
PER_HOST     = int(os.getenv("PER_HOST", "250"))

MIN_KEYS     = int(os.getenv("MIN_KEYS", "25"))
KEEP_KEYS    = 1
KILL_AMOUNT  = int(os.getenv("KILL_AMOUNT", "100"))
CHK_AMOUNT   = int(os.getenv("CHECK_AMOUNT", "50"))
CHK_COST     = int(os.getenv("CHK_COST", "1"))
FUK_COST     = int(os.getenv("FUK_COST", "2"))
VERIFY_BONUS = int(os.getenv("VERIFY_BONUS", "25"))
WEEKLY_BONUS = int(os.getenv("WEEKLY_BONUS", "25"))

POOL_CAP     = 400
KILLED_CAP   = 20000
BIN_CAP      = 5000
RETURN_URL   = "https://example.com/return"
STRIPE       = "https://api.stripe.com/v1"
PORT         = int(os.getenv("PORT", "0") or 0)
RENDER_URL   = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
KEEPALIVE    = 180
REVALIDATE   = 900
TIMEOUT_TOT  = 20
ALLOW_DIRECT = True

PROXY_CAP    = 140
PROXY_MIN    = 12
PROXY_HEALTH = 600
PROXY_ROTATE = 604800

EMOJI = {
    "owner":"👑","bot":"🤖","live":"✅","dead":"❌","killed":"🔪","already":"♻️",
    "otp":"⚠️","error":"🛠","expired":"⌛","card":"💳","bank":"🏦","money":"💵",
    "code":"🩺","msg":"📝","link":"🔗","ms":"⏱","key":"🔑","clock":"🕒","pool":"🎯",
    "ping":"🏓","stats":"📊","harvest":"🌱","min":"📉","amt":"💵","feed":"📡",
    "allow":"✅","revoke":"🗑","block":"🚫","unblock":"🔓","id":"🆔","warn":"⚠️",
    "ok":"👍","no":"👎","bar":"▰","empty":"▱","final":"🏁","memory":"🧠",
    "shield":"🛡","lock":"🔒","admin":"⚙️","user":"👤","speed":"⚡","up":"⏳",
    "queue":"📦","file":"📄","health":"💚","mode":"🔀","broadcast":"📢",
    "start":"🚀","check":"🔄","net":"🌐","proxy":"🧅","credit":"🪙",
    "fresh":"🌟","force":"💪","wait":"⌛","reload":"♻️","join":"🔗",
    "verify":"☑️","redeem":"🎁","gift":"🎟️","inf":"♾️","sleep":"😴",
    "port":"🔌","sep":"┠───────────────────",
    "top":"┏━━━━━━━━━━━━━━━━━━━","bottom":"┗━━━━━━━━━━━━━━━━━━━",
}

BANNER = {
    "LIVE":    f"{EMOJI['live']} <b>𝗟 𝗜 𝗩 𝗘</b>",
    "DEAD":    f"{EMOJI['dead']} <b>𝗗 𝗘 𝗔 𝗗</b>",
    "KILLED":  f"{EMOJI['killed']} <b>𝗞 𝗜 𝗟 𝗟 𝗘 𝗗</b>",
    "ALREADY": f"{EMOJI['already']} <b>𝗔𝗟𝗥𝗘𝗔𝗗𝗬 𝗕𝗟𝗢𝗖𝗞𝗘𝗗</b>",
    "OTP":     f"{EMOJI['otp']} <b>𝗟 𝗜 𝗩 𝗘 • 𝗢𝗧𝗣</b>",
    "ERROR":   f"{EMOJI['error']} <b>𝗘𝗥𝗥𝗢𝗥</b>",
    "EXPIRED": f"{EMOJI['expired']} <b>𝗘𝗫𝗣𝗜𝗥𝗘𝗗</b>",
}

TXT = {
    "generic_decline":"Card declined","do_not_honor":"Do not honor — declined",
    "insufficient_funds":"Insufficient funds","expired_card":"Expired card",
    "incorrect_cvc":"Incorrect CVC","incorrect_number":"Incorrect number",
    "invalid_expiry_month":"Invalid expiry month","invalid_expiry_year":"Invalid expiry year",
    "card_not_supported":"Not supported","transaction_not_allowed":"Not allowed",
    "not_permitted":"Not permitted","lost_card":"Lost card — blocked",
    "stolen_card":"Stolen card — blocked","pickup_card":"Pickup — already blocked",
    "restricted_card":"Card restricted / blocked","fraudulent":"Fraud flag",
    "processing_error":"Processing error","card_velocity_exceeded":"Limit already hit",
    "withdrawal_count_limit_exceeded":"Withdrawal limit hit",
    "call_issuer":"Call issuer","authentication_required":"OTP required",
    "approve_with_id":"Approve with ID",
}

VARIANTS = [
    {},
    {"payment_method_options[card][request_three_d_secure]": "any"},
    {"payment_method_options[card][request_three_d_secure]": "challenge"},
    {"payment_method_options[card][request_three_d_secure]": "any",
     "statement_descriptor_suffix": "KILL"},
]
BLOCKED_CODES = {"pickup_card","restricted_card","lost_card","stolen_card",
                 "card_velocity_exceeded","withdrawal_count_limit_exceeded"}
DECLINE_CODES = {"generic_decline","do_not_honor"}
RISK_CODES    = {"fraudulent","transaction_not_allowed","not_permitted",
                 "processing_error","try_again_later","approve_with_id","call_issuer"}
HARD_CODES    = {"incorrect_cvc","incorrect_number","invalid_expiry_month",
                 "invalid_expiry_year","expired_card","card_not_supported"}

TEST_CARD = {"type":"card","card[number]":"4242424242424242",
             "card[exp_month]":"12","card[exp_year]":"2030","card[cvc]":"123"}