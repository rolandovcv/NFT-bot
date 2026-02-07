import sys
import os
import json
import traceback
import requests
import re
from dotenv import load_dotenv
from requests import Session
from requests.exceptions import ConnectionError, Timeout, TooManyRedirects

from pyrogram import Client, filters, idle
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ParseMode

from pytonapi import AsyncTonapi


# ===== BANNER =====
def print_banner():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    RED = "\033[91m"
    RESET = "\033[0m"

    banner = f"""{RED}
███╗   ███╗ ██████╗ ███████╗ ██████╗ ██████╗ ██╗    ██╗
████╗ ████║██╔═══██╗██╔════╝██╔════╝██╔═══██╗██║    ██║
██╔████╔██║██║   ██║███████╗██║     ██║   ██║██║ █╗ ██║
██║╚██╔╝██║██║   ██║╚════██║██║     ██║   ██║██║███╗██║
██║ ╚═╝ ██║╚██████╔╝███████║╚██████╗╚██████╔╝╚███╔███╔╝
╚═╝     ╚═╝ ╚═════╝ ╚══════╝ ╚═════╝ ╚═════╝  ╚══╝╚══╝
{RESET}"""
    print(banner)


# ===== LOAD ENV =====
load_dotenv()

API_KEY = os.getenv("API_KEY")
CMC_API_KEY = os.getenv("CMC_API_KEY")
BOT_TOKEN = os.getenv("BOT_TOKEN")
APP_ID = int(os.getenv("APP_ID"))
APP_HASH = os.getenv("APP_HASH")
SUDO_ID = int(os.getenv("SUDO_ID"))

SUDO_LIST = [SUDO_ID]
MODE = {"mode": "ALL_MODE"}


# ===== COINMARKETCAP =====
CMC_URL = "https://pro-api.coinmarketcap.com/v2/cryptocurrency/quotes/latest"
CMC_PARAMS = {"id": "11419", "convert": "USD"}
CMC_HEADERS = {
    "Accepts": "application/json",
    "X-CMC_PRO_API_KEY": CMC_API_KEY,
}

session = Session()
session.headers.update(CMC_HEADERS)


# ===== BOT =====
Bot = Client("NFT", APP_ID, APP_HASH, bot_token=BOT_TOKEN)


# ===== HELPERS =====
def Get_ton_price():
    try:
        response = session.get(CMC_URL, params=CMC_PARAMS)
        data = json.loads(response.text)
        price = data["data"]["11419"]["quote"]["USD"]["price"]
        return {"state": True, "price": round(price, 2)}
    except (ConnectionError, Timeout, TooManyRedirects) as e:
        return {"state": False, "error": e}


def get_usd_to_egp():
    try:
        url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"

        payload = {
            "asset": "USDT",
            "fiat": "EGP",
            "merchantCheck": False,
            "page": 1,
            "payTypes": [],
            "publisherType": None,
            "rows": 1,
            "tradeType": "SELL"
        }

        headers = {
            "Content-Type": "application/json"
        }

        res = requests.post(url, json=payload, headers=headers, timeout=5).json()

        price = res["data"][0]["adv"]["price"]
        return round(float(price), 2)

    except Exception:
        return None



# ===== NFT SEARCH =====
async def NFT(user, m):
    msg = await m.reply("⚡️")
    tonapi = AsyncTonapi(api_key=API_KEY)

    user = user.replace("@", "")

    try:
        dns = await tonapi.dns.get_info(f"{user}.t.me")
    except Exception:
        await msg.edit(
            "<b>❌ اليوزر مش مرفوع منصة</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("Support", url="https://t.me/t_z_x")]]
            )
        )
        return

    ACCOUNT_ID = dns.item.owner.address.to_raw()

    account = await tonapi.accounts.get_info(ACCOUNT_ID)
    result = await tonapi.accounts.get_nfts(ACCOUNT_ID)

    ton_price_ = Get_ton_price()
    usd_to_egp = get_usd_to_egp()

    usernames = ""
    number = ""
    other_nft = ""
    balance = ""

    SEPARATOR = " ⚊ "

    num = 0
    other_num = 0
    number_num = 0

    ton_amount = account.balance.to_amount()

    if ton_price_["state"]:
        usd_amount = ton_amount * ton_price_["price"]
        if usd_to_egp:
            egp_amount = usd_amount * usd_to_egp
            balance = f"<code>{ton_amount}</code> TON ≈ {round(usd_amount,2)}$ ≈ {round(egp_amount,2)} EGP"
        else:
            balance = f"<code>{ton_amount}</code> TON ≈ {round(usd_amount,2)}$"
    else:
        balance = f"<code>{ton_amount}</code> TON"

    for nft in result.nft_items:
        if nft.metadata and "name" in nft.metadata and "description" in nft.metadata:
            name = nft.metadata["name"]
            desc = nft.metadata["description"]

            link = None
            if "#" in name:
                title, nft_id = name.split("#", 1)
                clean_title = title.replace(" ", "")
                link = f"https://t.me/nft/{clean_title}-{nft_id}"

            if "telegram" in desc.lower():
                if num < 140:
                    usernames += f'<a href="{link}">{name}</a>{SEPARATOR}' if link else f"{name}{SEPARATOR}"
                    num += 1
            elif "The anonymous number " in desc:
                number += f'<a href="{link}">{name.replace(" ", "")}</a>{SEPARATOR}' if link else f"{name.replace(" ", "")}{SEPARATOR}"
                number_num += 1
            else:
                other_nft += f'<a href="{link}">{name}</a>{SEPARATOR}' if link else f"{name}{SEPARATOR}"
                other_num += 1

    usernames = usernames.rstrip(SEPARATOR) or "~ No user found 🚫."
    number = number.rstrip(SEPARATOR) or "~ No number found 🚫."
    other_nft = other_nft.rstrip(SEPARATOR) or "~ No more nft 🚫."

    text = (
        f"<b>❖ Wallet :</b> <code>{account.address.to_userfriendly()}</code>\n"
        "━━━━⟪⟫━━━━\n"
        f"<b>❖ Balance :</b> {balance}\n"
        "━━━━⟪⟫━━━━\n"
        f"<b>❖ Users ({num})</b> :\n{usernames}\n"
        "━━━━⟪⟫━━━━\n"
        f"<b>❖ Numbers ({number_num})</b> :\n{number}\n"
        "━━━━⟪⟫━━━━\n"
        f"<b>❖ Nft gifts ({other_num})</b> :\n{other_nft}"
    )
     
    text = text.encode("utf-8", "ignore").decode("utf-8")

    await msg.edit(
        text,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("𝗠𝗢𝗦𝗖𝗢𝗪", url="https://t.me/xz_at")]]
        )
    )


# ===== COMMANDS =====
@Bot.on_message(filters.command("start") & filters.private)
async def start(_, m):
    await m.reply(
        f"**Welcome,** {m.from_user.mention()}\n"
        "**~ Explore any NFT username instantly ⚡️**\n"
        "**~ Tap HELP to discover all commands**",
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("𝗢𝗪𝗡𝗘𝗥", user_id=SUDO_ID),
                    InlineKeyboardButton("𝗗𝗘𝗩𝗘𝗟𝗢𝗣𝗘𝗥", user_id=SUDO_ID)
                ],
                [InlineKeyboardButton("𝗛𝗘𝗟𝗣", callback_data="Help")]
            ]
        )
    )
@Bot.on_callback_query(filters.regex("^Help$"))
async def help_callback(_, q):
    await q.message.edit(
        "<b>- 𝗛𝗘𝗟𝗣 </b>\n\n"
        "🔹 <b>وظيفة البوت:</b>\n\n"
        "• 🔍 فحص NFT usernames على TON\n"
        "• 💰 تحويل العملات (TON / USD / EGP / ASIA)\n"
        "• 🧮 آلة حاسبة بالعملات\n\n"
        "━━━━━━━━━━━━\n"
        "<b>Examples 📌 :</b>\n\n"
        "• <code>@username</code>\n"
        "• <code>1 ton</code>\n"
        "• <code>50 egp</code>\n"
        "• <code>10+5 ton</code>\n"
        "• <code>100/2 usd</code>\n\n"
        "━━━━━━━━━━━━\n"
        "Support🆘:",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("Support", url="https://t.me/t_z_x")],
                [InlineKeyboardButton("𝗕𝗮𝗰𝗸", callback_data="BackToStart")]
            ]
        )
    )
@Bot.on_callback_query(filters.regex("^BackToStart$"))
async def back_to_start(_, q):
    await q.message.edit(
        f"**Welcome,** {q.from_user.mention()}\n"
        "**~ Explore any NFT username instantly ⚡️**\n"
        "**~ Tap HELP to discover all commands**",
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("𝗢𝗪𝗡𝗘𝗥", user_id=SUDO_ID),
                    InlineKeyboardButton("𝗗𝗘𝗩𝗘𝗟𝗢𝗣𝗘𝗥", user_id=SUDO_ID)
                ],
                [InlineKeyboardButton("𝗛𝗘𝗟𝗣", callback_data="Help")]
            ]
        )
    )


@Bot.on_message(filters.command("mode") & filters.user(SUDO_LIST) & filters.private)
async def Mode(_, m):
    state = "SUDO" if MODE["mode"] == "SUDO_MODE" else "ALL"
    await m.reply(
        f"MODE: ( {state} )\n"
        "~ ALL, all users can use bot\n"
        "~ SUDO, sudo users only can use bot"
    )


@Bot.on_message(filters.regex(r"^@[A-Za-z0-9_]+$"))
async def nft_search(_, m):
    if MODE["mode"] != "SUDO_MODE" or m.from_user.id in SUDO_LIST:
        await NFT(m.text, m)
    else:
        await m.reply("~ Sudo mode only.")


@Bot.on_message(filters.regex(r"^تون$"))
async def ton_price(_, m):
    try:
        price = Get_ton_price()["price"]
        await m.reply(f"{price}$")
    except Exception:
        await m.reply("~ ERROR")


# ===== PRIORITY FIX (FORCE BEFORE OLD HANDLERS) =====
@Bot.on_message(
    filters.regex(
        r"^\s*\d+(\.\d+)?\s*(ton|تون|usd|us|usdt|asia|اسيا|آسيا|egy|egp|جنيه|جنية|دولار)\s*$",
        flags=re.IGNORECASE
    ),
    group=-1
)
async def currency_converter_priority(_, m):
    try:
        txt = m.text.strip().lower()

        num = re.search(r"\d+(\.\d+)?", txt)
        if not num:
            await m.reply("~ No number found 🚫")
            return

        amount = float(num.group())
        currency = txt.replace(num.group(), "").strip()

        ton_data = Get_ton_price()
        if not ton_data["state"]:
            await m.reply("~ ERROR")
            return

        ton_price = ton_data["price"]
        usd_to_egp = get_usd_to_egp()
        if not usd_to_egp:
            await m.reply("~ ERROR")
            return

        ASIA_USDT = 0.58

        if currency in ["usd", "us", "usdt", "دولار"]:
            base = amount
            first = "USD"
        elif currency in ["ton", "تون"]:
            base = amount * ton_price
            first = "TON"
        elif currency in ["asia", "اسيا", "آسيا"]:
            base = amount * ASIA_USDT
            first = "ASIA"
        elif currency in ["egy", "egp", "جنيه", "جنية"]:
            base = amount / usd_to_egp
            first = "EGP"
        else:
            return

        values = {
            "TON": round(base / ton_price, 2),
            "USD": round(base, 2),
            "EGP": round(base * usd_to_egp, 2),
            "ASIA": round(base / ASIA_USDT, 2),
        }

        text = (
         f"≈ <code>{values['TON']:.2f} TON</code>\n"
         f"≈ <code>{values['USD']:.2f} USD</code>\n"
         f"≈ <code>{values['EGP']:.2f} EGP</code>\n"
         f"≈ <code>{values['ASIA']:.2f} ASIA</code>"
    )

        await m.reply(text, parse_mode=ParseMode.HTML)


    except Exception:
        await m.reply("~ ERROR")
# ===== PRIORITY FIX (SIMPLE CALCULATOR) =====
@Bot.on_message(
    filters.regex(
        r"^\s*\d+(\.\d+)?\s*([+\-*/÷×])\s*\d+(\.\d+)?\s*$"
    ),
    group=-1
)
async def simple_calculator(_, m):
    try:
        txt = m.text.strip()

        # normalize operators
        expr = (
            txt.replace("÷", "/")
               .replace("×", "*")
        )

        # safe eval (numbers + operators only)
        if not re.match(r"^[0-9+\-*/.\s]+$", expr):
            await m.reply("~ Invalid expression ❌")
            return

        result = eval(expr)

        await m.reply(f"<b>{txt} = {round(result, 4)}</b>")

    except ZeroDivisionError:
        await m.reply("~ Division by zero ❌")
    except Exception:
        await m.reply("~ ERROR")
# ===== PRIORITY FIX (CALC + CURRENCY FORMAT) =====
@Bot.on_message(
    filters.regex(
        r"^\s*[\d+\-*/×÷().\s]+\s*(ton|تون|usd|us|usdt|egy|egp|جنيه|جنية|asia|اسيا|آسيا)\s*$",
        flags=re.IGNORECASE
    ),
    group=-1
)
async def calc_currency_converter(_, m):
    try:
        txt = m.text.strip().lower()

        # extract currency
        currency = re.findall(
            r"(ton|تون|usd|us|usdt|egy|egp|جنيه|جنية|asia|اسيا|آسيا)",
            txt
        )[0]

        # extract expression
        expr = re.sub(
            r"(ton|تون|usd|us|usdt|egy|egp|جنيه|جنية|asia|اسيا|آسيا)",
            "",
            txt
        ).strip()

        expr = expr.replace("×", "*").replace("÷", "/")

        if not re.match(r"^[0-9+\-*/().\s]+$", expr):
            await m.reply("~ Invalid expression ❌")
            return

        amount = eval(expr)

        ton_data = Get_ton_price()
        if not ton_data["state"]:
            await m.reply("~ ERROR")
            return

        ton_price = ton_data["price"]
        usd_to_egp = get_usd_to_egp()
        if not usd_to_egp:
            await m.reply("~ ERROR")
            return

        ASIA_USDT = 0.58

        # normalize currency
        if currency in ["usd", "us", "usdt"]:
            base = amount
            first = "USD"
        elif currency in ["ton", "تون"]:
            base = amount * ton_price
            first = "TON"
        elif currency in ["asia", "اسيا", "آسيا"]:
            base = amount * ASIA_USDT
            first = "ASIA"
        elif currency in ["egp", "egy",  "جنيه", "جنية"]:
            base = amount / usd_to_egp
            first = "EGP"
        else:
            return

        values = {
            "TON": base / ton_price,
            "USD": base,
            "EGP": base * usd_to_egp,
            "ASIA": base / ASIA_USDT
        }

        order = ["TON", "USD", "EGP", "ASIA"]

        order.remove(first)
        order.insert(0, first)

        text = (
         f"≈ <code>{values['TON']:.2f} TON</code>\n"
         f"≈ <code>{values['USD']:.2f} USD</code>\n"
         f"≈ <code>{values['EGP']:.2f} EGP</code>\n"
         f"≈ <code>{values['ASIA']:.2f} ASIA</code>"
          )

        await m.reply(text, parse_mode=ParseMode.HTML)




    except ZeroDivisionError:
        await m.reply("~ Division by zero ❌")
    except Exception:
        await m.reply("~ ERROR")
# ===== TELEGRAM STARS CONVERTER =====
@Bot.on_message(
    filters.regex(
        r"^\s*\d+(\.\d+)?\s*(star|stars|نجمه|نجمة)\s*$",
        flags=re.IGNORECASE
    ),
    group=-1
)
async def telegram_stars_converter(_, m):
    try:
        txt = m.text.strip().lower()

        num = re.search(r"\d+(\.\d+)?", txt)
        if not num:
            await m.reply("~ No number found 🚫")
            return

        stars = float(num.group())

        # 100 stars = 1.5 USDT
        STAR_USDT = 1.5 / 100
        usd_value = stars * STAR_USDT

        ton_data = Get_ton_price()
        if not ton_data["state"]:
            await m.reply("~ ERROR")
            return

        ton_price = ton_data["price"]
        usd_to_egp = get_usd_to_egp()
        if not usd_to_egp:
            await m.reply("~ ERROR")
            return

        ASIA_USDT = 0.58

        values = {
            "TON": usd_value / ton_price,
            "USDT": usd_value,
            "EGP": usd_value * usd_to_egp,
            "ASIA": usd_value / ASIA_USDT
        }

        text = (
         f"≈ <code>{values['TON']:.2f} TON</code>\n"
         f"≈ <code>{values['USDT']:.2f} USDT</code>\n"
         f"≈ <code>{values['EGP']:.2f} EGP</code>\n"
         f"≈ <code>{values['ASIA']:.2f} ASIA</code>"
         )

        await m.reply(text, parse_mode=ParseMode.HTML)


    except Exception:
        await m.reply("~ ERROR")

@Bot.on_message(
    filters.regex(r"^(منصه|منصة|web|website)$")
)
async def fragment_platform(_, m):
    await m.reply("𝗪𝗲𝗯𝘀𝗶𝘁𝗲 (https://fragment.com)")

# ===== MAIN =====
if __name__ == "__main__":
    print_banner()
    Bot.start()
    print(f"[M] @{Bot.me.username} | Check Me ")
    Bot.send_message(SUDO_ID, "**Try Me** /start")
    idle()
