import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import *
from database import *
import time

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ══════ STATES ══════
states = {}

def get_st(uid):
    return states.get(uid, {}).get("s")

def set_st(uid, s, **d):
    if uid not in states:
        states[uid] = {"s": None, "d": {}}
    states[uid]["s"] = s
    states[uid]["d"].update(d)

def get_d(uid):
    return states.get(uid, {}).get("d", {})

def clr(uid):
    states.pop(uid, None)

# ══════ SAFE EDIT ══════
def safe_send(cid, mid, text, kb):
    """Удаляет старое сообщение и отправляет новое — работает всегда"""
    try:
        bot.delete_message(cid, mid)
    except:
        pass
    bot.send_message(cid, text, reply_markup=kb)

def safe_edit(cid, mid, text, kb):
    """Пытается отредактировать, если не получается — удаляет и шлёт новое"""
    try:
        bot.edit_message_text(text, cid, mid, reply_markup=kb)
    except:
        safe_send(cid, mid, text, kb)

# ══════ TIME ══════
def ago(ts):
    d = int(time.time()) - ts
    if d < 60: return "только что"
    if d < 3600: return f"{d//60} мин."
    if d < 86400: return f"{d//3600} ч."
    if d < 604800: return f"{d//86400} дн."
    from datetime import datetime
    return datetime.fromtimestamp(ts).strftime("%d.%m.%Y")

def star(r):
    return "⭐" * int(r) + "☆" * (5 - int(r))

# ══════ FORMAT ══════
def ad_card(ad, seller=None):
    ci = CATEGORIES.get(ad['category'], {})
    em = ci.get('emoji', '📦')
    cn = ci.get('name', '?')
    si = SUBCATEGORIES.get(ad['category'], {})
    sn = si.get(ad['subcategory'], '?')
    t = (
        f"╔══════════════════════╗\n"
        f"  {em} <b>{ad['title']}</b>\n"
        f"╚══════════════════════╝\n\n"
        f"📂 <b>Категория:</b> {cn}\n"
        f"🏷 <b>Тип:</b> {sn}\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📝 <b>Описание:</b>\n{ad['description']}\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 <b>Цена:</b> <code>{ad['price']}</code>\n"
        f"🌐 <b>Сервер:</b> {ad['server']}\n"
        f"👁 <b>Просмотры:</b> {ad['views']}\n"
        f"🕐 {ago(ad['created_at'])}\n"
        f"🆔 <code>#{ad['id']}</code>\n"
    )
    if seller:
        vip = " 👑" if seller.get('is_vip') else ""
        t += (
            f"\n━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 <b>{seller['full_name']}</b>{vip}\n"
            f"📊 {star(seller['rating'])} ({seller['rating']})\n"
            f"🤝 Сделок: {seller['deals']}\n"
        )
    return t

# ══════ KEYBOARDS ══════
def kb_menu():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.row(
        InlineKeyboardButton("🏎 Авто", callback_data="cat_cars"),
        InlineKeyboardButton("🏠 Дома", callback_data="cat_houses"))
    kb.row(
        InlineKeyboardButton("🏢 Бизнесы", callback_data="cat_business"),
        InlineKeyboardButton("💎 Аксессуары", callback_data="cat_accessories"))
    kb.row(InlineKeyboardButton("📝 Разместить объявление", callback_data="create"))
    kb.row(
        InlineKeyboardButton("🔍 Поиск", callback_data="search"),
        InlineKeyboardButton("❤️ Избранное", callback_data="favs"))
    kb.row(
        InlineKeyboardButton("👤 Профиль", callback_data="profile"),
        InlineKeyboardButton("📋 Мои объявления", callback_data="myads"))
    kb.row(
        InlineKeyboardButton("📊 Статистика", callback_data="stats"),
        InlineKeyboardButton("ℹ️ Помощь", callback_data="help"))
    return kb

def kb_back():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🏠 Меню", callback_data="menu"))
    return kb

def kb_cancel():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
    return kb

def kb_cat(cat):
    kb = InlineKeyboardMarkup(row_width=2)
    btns = []
    for k, n in SUBCATEGORIES.get(cat, {}).items():
        btns.append(InlineKeyboardButton(n, callback_data=f"sub_{cat}_{k}"))
    kb.add(*btns)
    kb.row(InlineKeyboardButton("📋 Все", callback_data=f"br_{cat}_0"))
    kb.row(InlineKeyboardButton("🔙 Назад", callback_data="menu"))
    return kb

def kb_nav(aid, cat, off, tot, owner=False, faved=False, sub=None):
    kb = InlineKeyboardMarkup(row_width=3)
    nav = []
    if off > 0:
        p = f"sbr_{cat}_{sub}_{off-1}" if sub else f"br_{cat}_{off-1}"
        nav.append(InlineKeyboardButton("⬅️", callback_data=p))
    nav.append(InlineKeyboardButton(f"{off+1}/{tot}", callback_data="x"))
    if off < tot - 1:
        p = f"sbr_{cat}_{sub}_{off+1}" if sub else f"br_{cat}_{off+1}"
        nav.append(InlineKeyboardButton("➡️", callback_data=p))
    kb.row(*nav)
    ft = "💔 Убрать" if faved else "❤️ Сохранить"
    fd = f"uf_{aid}" if faved else f"af_{aid}"
    kb.row(InlineKeyboardButton(ft, callback_data=fd),
           InlineKeyboardButton("✉️ Написать", callback_data=f"ct_{aid}"))
    if owner:
        kb.row(InlineKeyboardButton("🗑 Удалить", callback_data=f"da_{aid}"))
    else:
        kb.row(InlineKeyboardButton("⚠️ Жалоба", callback_data=f"rp_{aid}"))
    kb.row(InlineKeyboardButton("🔙 Категория", callback_data=f"cat_{cat}"),
           InlineKeyboardButton("🏠 Меню", callback_data="menu"))
    return kb

# ══════ WELCOME ══════
WELCOME = """
╔═══════════════════════════════╗
  🏪 <b>GRAND MARKET</b> 🏪
  <i>Маркетплейс Grand Mobile</i>
╚═══════════════════════════════╝

🎮 Добро пожаловать в <b>GrandMarket</b>!

┌─────────────────────────────┐
│ 🏎 Покупай <b>авто</b>                    │
│ 🏠 Торгуй <b>недвижимостью</b>       │
│ 🏢 Открывай <b>бизнесы</b>              │
│ 💎 Находи <b>аксессуары</b>            │
└─────────────────────────────┘
"""

# ══════ /start ══════
@bot.message_handler(commands=['start'])
def cmd_start(m):
    uid = m.from_user.id
    clr(uid)
    if is_banned(uid):
        bot.send_message(uid, "🚫 Вы заблокированы.")
        return
    add_user(uid, m.from_user.username, m.from_user.full_name)
    t = WELCOME + f"\n📊 <b>Объявлений:</b> {total_ads()}\n\n⚡ Выбери действие:"
    bot.send_message(uid, t, reply_markup=kb_menu())

@bot.message_handler(commands=['admin'])
def cmd_admin(m):
    if m.from_user.id not in ADMINS: return
    kb = InlineKeyboardMarkup(row_width=2)
    kb.row(InlineKeyboardButton("📊 Стата", callback_data="adms"),
           InlineKeyboardButton("⚠️ Жалобы", callback_data="admr"))
    kb.row(InlineKeyboardButton("🏠 Меню", callback_data="menu"))
    bot.send_message(m.chat.id, "🛠 <b>Админ-панель</b>", reply_markup=kb)

# ══════ CALLBACKS ══════
@bot.callback_query_handler(func=lambda c: True)
def cb(call):
    uid = call.from_user.id
    d = call.data
    cid = call.message.chat.id
    mid = call.message.id

    try:
        # ── MENU ──
        if d == "menu":
            clr(uid)
            t = WELCOME + f"\n📊 <b>Объявлений:</b> {total_ads()}\n\n⚡ Выбери:"
            safe_edit(cid, mid, t, kb_menu())

        elif d == "cancel":
            clr(uid)
            t = WELCOME + f"\n📊 <b>Объявлений:</b> {total_ads()}"
            safe_edit(cid, mid, t, kb_menu())

        elif d == "x":
            bot.answer_callback_query(call.id)
            return

        elif d == "help":
            t = (
                "╔══════════════════════╗\n"
                "  ℹ️ <b>ПОМОЩЬ</b>\n"
                "╚══════════════════════╝\n\n"
                "🔹 Выбери категорию → листай ⬅️➡️\n"
                "🔹 «📝 Разместить» → 6 шагов\n"
                "🔹 🔍 — поиск по названию\n"
                "🔹 ❤️ — добавить в избранное\n\n"
                "📌 Спам и обман = бан"
            )
            safe_edit(cid, mid, t, kb_back())

        elif d == "stats":
            t = f"📊 <b>Статистика</b>\n\n👥 Юзеров: {count_users()}\n📋 Объявлений: {total_ads()}"
            safe_edit(cid, mid, t, kb_back())

        # ── CATEGORY ──
        elif d.startswith("cat_"):
            cat = d[4:]
            if cat not in CATEGORIES: return
            ci = CATEGORIES[cat]
            tot = count_cat(cat)
            st = ""
            for k, n in SUBCATEGORIES.get(cat, {}).items():
                st += f"  {n} — <b>{count_subcat(cat, k)}</b>\n"
            t = (
                f"╔══════════════════════╗\n"
                f"  {ci['emoji']} <b>{ci['name']}</b>\n"
                f"╚══════════════════════╝\n\n"
                f"📝 {ci['desc']}\n📊 <b>Всего:</b> {tot}\n\n{st}\n👇 Выберите:"
            )
            safe_edit(cid, mid, t, kb_cat(cat))

        elif d.startswith("sub_"):
            p = d[4:].split("_", 1)
            cat, sub = p[0], p[1]
            tot = count_subcat(cat, sub)
            if tot == 0:
                sn = SUBCATEGORIES.get(cat, {}).get(sub, '?')
                safe_edit(cid, mid, f"📭 <b>{sn}</b> — пусто.", kb_back())
                return
            show_page(call, cat, 0, sub)

        elif d.startswith("br_"):
            p = d[3:].split("_")
            show_page(call, p[0], int(p[1]))

        elif d.startswith("sbr_"):
            p = d[4:].split("_")
            show_page(call, p[0], int(p[2]), p[1])

        # ── FAVORITES ──
        elif d.startswith("af_"):
            aid = int(d[3:])
            r = add_fav(uid, aid)
            bot.answer_callback_query(call.id, "❤️ Добавлено!" if r else "Уже есть")
            return

        elif d.startswith("uf_"):
            aid = int(d[3:])
            remove_fav(uid, aid)
            bot.answer_callback_query(call.id, "💔 Убрано")
            return

        elif d == "favs":
            favs = get_favs(uid)
            if not favs:
                safe_edit(cid, mid, "❤️ <b>Избранное пусто.</b>\n\nНажми ❤️ на объявлении!", kb_back())
                return
            kb = InlineKeyboardMarkup(row_width=1)
            for a in favs:
                em = CATEGORIES.get(a['category'], {}).get('emoji', '📦')
                kb.add(InlineKeyboardButton(f"{em} {a['title'][:30]} — {a['price']}", callback_data=f"vf_{a['id']}"))
            kb.row(InlineKeyboardButton("🏠 Меню", callback_data="menu"))
            safe_edit(cid, mid, f"❤️ <b>Избранное ({len(favs)})</b>\n\n👇 Выберите:", kb)

        elif d.startswith("vf_"):
            aid = int(d[3:])
            show_single(call, aid, back="favs")

        # ── CONTACT ──
        elif d.startswith("ct_"):
            aid = int(d[3:])
            ad = get_ad(aid)
            if not ad:
                bot.answer_callback_query(call.id, "❌")
                return
            s = get_user(ad['user_id'])
            if not s:
                bot.answer_callback_query(call.id, "❌")
                return
            if s['username']:
                link = f"@{s['username']}"
                url = f"https://t.me/{s['username']}"
            else:
                link = f"ID: {s['user_id']}"
                url = None
            t = f"✉️ <b>Продавец</b>\n\n👤 {s['full_name']}\n🔗 {link}\n"
            if s['phone']: t += f"📱 {s['phone']}\n"
            t += f"\n📦 {ad['title']}\n💰 {ad['price']}"
            kb = InlineKeyboardMarkup()
            if url: kb.add(InlineKeyboardButton("✉️ Написать", url=url))
            kb.add(InlineKeyboardButton("🏠 Меню", callback_data="menu"))
            safe_edit(cid, mid, t, kb)

        # ── CREATE ──
        elif d == "create":
            c = count_user_ads(uid)
            if c >= MAX_ADS:
                safe_edit(cid, mid, f"⚠️ Лимит! {c}/{MAX_ADS}", kb_back())
                return
            set_st(uid, "nc")
            kb = InlineKeyboardMarkup(row_width=2)
            for k, v in CATEGORIES.items():
                kb.add(InlineKeyboardButton(v['name'], callback_data=f"nc_{k}"))
            kb.row(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
            safe_edit(cid, mid, "📝 <b>Шаг 1/6:</b> Категория\n\n👇 Выберите:", kb)

        elif d.startswith("nc_"):
            cat = d[3:]
            set_st(uid, "ns", category=cat)
            kb = InlineKeyboardMarkup(row_width=2)
            for k, n in SUBCATEGORIES.get(cat, {}).items():
                kb.add(InlineKeyboardButton(n, callback_data=f"ns_{k}"))
            kb.row(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
            cn = CATEGORIES[cat]['name']
            safe_edit(cid, mid, f"✅ {cn}\n\n🏷 <b>Шаг 2/6:</b> Подкатегория", kb)

        elif d.startswith("ns_"):
            sub = d[3:]
            set_st(uid, "nt", subcategory=sub)
            safe_edit(cid, mid,
                "✏️ <b>Шаг 3/6:</b> Название\n\n"
                "📌 Напишите название:\n"
                "<i>Пример: BMW M5 E60 тюнинг</i>", kb_cancel())

        elif d.startswith("nsrv_"):
            idx = int(d[5:])
            srv = SERVERS[idx]
            set_st(uid, "np", server=srv)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("⏭ Пропустить", callback_data="skip"))
            kb.add(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
            safe_edit(cid, mid, f"✅ {srv}\n\n📸 Отправьте фото или пропустите:", kb)

        elif d == "skip":
            set_st(uid, "nconf", photo="")
            show_preview(cid, mid, uid)

        elif d == "publish":
            dd = get_d(uid)
            add_user(uid, call.from_user.username, call.from_user.full_name)
            aid = create_ad(uid, dd.get('category',''), dd.get('subcategory',''),
                           dd.get('title',''), dd.get('description',''),
                           dd.get('price',''), dd.get('server',''), dd.get('photo',''))
            clr(uid)
            safe_edit(cid, mid,
                f"╔══════════════════════╗\n"
                f"  ✅ <b>ОПУБЛИКОВАНО!</b>\n"
                f"╚══════════════════════╝\n\n"
                f"🎉 <b>#{aid}</b> размещено!\n"
                f"📛 {dd.get('title','')}\n💰 {dd.get('price','')}", kb_menu())

        # ── PROFILE ──
        elif d == "profile":
            u = get_user(uid)
            if not u:
                bot.answer_callback_query(call.id, "Нажми /start")
                return
            ac = count_user_ads(uid)
            fc = count_favs(uid)
            vip = " 👑" if u.get('is_vip') else ""
            un = f"@{u['username']}" if u['username'] else "—"
            t = (
                f"╔══════════════════════╗\n"
                f"  👤 <b>ПРОФИЛЬ</b>{vip}\n"
                f"╚══════════════════════╝\n\n"
                f"📛 {u['full_name']}\n🔗 {un}\n"
                f"📱 {u['phone'] or '—'}\n🌐 {u['server'] or '—'}\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"📊 {star(u['rating'])} ({u['rating']})\n"
                f"🤝 Сделок: {u['deals']}\n📋 Объявлений: {ac}\n❤️ Избранное: {fc}"
            )
            kb = InlineKeyboardMarkup(row_width=2)
            kb.row(InlineKeyboardButton("📱 Телефон", callback_data="ephone"),
                   InlineKeyboardButton("🌐 Сервер", callback_data="esrv"))
            kb.row(InlineKeyboardButton("🏠 Меню", callback_data="menu"))
            safe_edit(cid, mid, t, kb)

        elif d == "ephone":
            set_st(uid, "ephone")
            safe_edit(cid, mid, "📱 Введите телефон:", kb_cancel())

        elif d == "esrv":
            set_st(uid, "esrv")
            kb = InlineKeyboardMarkup(row_width=2)
            for i, s in enumerate(SERVERS):
                kb.add(InlineKeyboardButton(s, callback_data=f"psrv_{i}"))
            kb.row(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
            safe_edit(cid, mid, "🌐 Выберите сервер:", kb)

        elif d.startswith("psrv_"):
            idx = int(d[5:])
            update_user(uid, server=SERVERS[idx])
            clr(uid)
            safe_edit(cid, mid, f"✅ Сервер: {SERVERS[idx]}", kb_menu())

        # ── MY ADS ──
        elif d == "myads":
            ads = get_user_ads(uid)
            if not ads:
                safe_edit(cid, mid, "📋 <b>Нет объявлений.</b>\n\nНажми «📝 Разместить»!", kb_back())
                return
            kb = InlineKeyboardMarkup(row_width=1)
            for a in ads:
                em = "🟢" if a['status']=='active' else "🔴"
                kb.add(InlineKeyboardButton(f"{em} {a['title'][:35]}", callback_data=f"ma_{a['id']}"))
            kb.row(InlineKeyboardButton("📝 Создать", callback_data="create"))
            kb.row(InlineKeyboardButton("🏠 Меню", callback_data="menu"))
            ac = sum(1 for a in ads if a['status']=='active')
            safe_edit(cid, mid, f"📋 <b>Мои объявления</b>\n\n🟢 Активных: {ac}", kb)

        elif d.startswith("ma_"):
            aid = int(d[3:])
            ad = get_ad(aid)
            if not ad: return
            s = get_user(ad['user_id'])
            t = ad_card(ad, s)
            st = "🟢 Активно" if ad['status']=='active' else "🔴 Скрыто"
            t += f"\n📊 <b>Статус:</b> {st}"
            kb = InlineKeyboardMarkup(row_width=2)
            if ad['status']=='active':
                kb.add(InlineKeyboardButton("⏸ Скрыть", callback_data=f"hi_{aid}"))
            else:
                kb.add(InlineKeyboardButton("▶️ Вернуть", callback_data=f"sh_{aid}"))
            kb.add(InlineKeyboardButton("🗑 Удалить", callback_data=f"da_{aid}"))
            kb.row(InlineKeyboardButton("🔙 Объявления", callback_data="myads"),
                   InlineKeyboardButton("🏠 Меню", callback_data="menu"))
            safe_edit(cid, mid, t, kb)

        elif d.startswith("hi_"):
            aid = int(d[3:])
            set_status(aid, "hidden")
            bot.answer_callback_query(call.id, "⏸ Скрыто")
            return

        elif d.startswith("sh_"):
            aid = int(d[3:])
            set_status(aid, "active")
            bot.answer_callback_query(call.id, "▶️ Активно")
            return

        elif d.startswith("da_"):
            aid = int(d[3:])
            kb = InlineKeyboardMarkup()
            kb.row(InlineKeyboardButton("✅ Да", callback_data=f"cd_{aid}"),
                   InlineKeyboardButton("❌ Нет", callback_data="myads"))
            safe_edit(cid, mid, "⚠️ <b>Удалить?</b>", kb)

        elif d.startswith("cd_"):
            aid = int(d[3:])
            ad = get_ad(aid)
            if ad and (ad['user_id']==uid or uid in ADMINS):
                delete_ad(aid)
            safe_edit(cid, mid, "🗑 <b>Удалено.</b>", kb_menu())

        # ── SEARCH ──
        elif d == "search":
            set_st(uid, "search")
            safe_edit(cid, mid,
                "🔍 <b>ПОИСК</b>\n\n🔎 Введите запрос:\n<i>BMW, Пентхаус, Магазин...</i>", kb_cancel())

        elif d.startswith("vs_"):
            aid = int(d[3:])
            show_single(call, aid, back="search")

        # ── REPORT ──
        elif d.startswith("rp_"):
            aid = int(d[3:])
            set_st(uid, "report", rad=aid)
            safe_edit(cid, mid, "⚠️ <b>Жалоба</b>\n\n📝 Опишите причину:", kb_cancel())

        # ── ADMIN ──
        elif d == "adms":
            if uid not in ADMINS: return
            rr = get_reports()
            t = f"📊 Юзеры: {count_users()}\n📋 Объявления: {total_ads()}\n⚠️ Жалобы: {len(rr)}"
            safe_edit(cid, mid, t, kb_back())

        elif d == "admr":
            if uid not in ADMINS: return
            rr = get_reports()
            if not rr:
                t = "✅ Жалоб нет!"
            else:
                t = f"⚠️ <b>Жалобы ({len(rr)}):</b>\n\n"
                for r in rr[:10]:
                    a = get_ad(r['ad_id'])
                    an = a['title'] if a else "удалено"
                    t += f"#{r['id']} 📦{an}\n📝{r['reason']}\n\n"
            safe_edit(cid, mid, t, kb_back())

        bot.answer_callback_query(call.id)
    except Exception as e:
        print(f"CB Error: {e}")
        try: bot.answer_callback_query(call.id)
        except: pass


# ══════ SHOW PAGE ══════
def show_page(call, cat, off, sub=None):
    cid = call.message.chat.id
    mid = call.message.id
    uid = call.from_user.id

    if sub:
        ads = get_ads_subcat(cat, sub, off, 1)
        tot = count_subcat(cat, sub)
    else:
        ads = get_ads_cat(cat, off, 1)
        tot = count_cat(cat)

    if not ads:
        safe_edit(cid, mid, "📭 <b>Пусто.</b>", kb_back())
        return

    ad = ads[0]
    s = get_user(ad['user_id'])
    inc_views(ad['id'])
    owner = uid == ad['user_id']
    faved = is_fav(uid, ad['id'])
    t = ad_card(ad, s)
    kb = kb_nav(ad['id'], cat, off, tot, owner, faved, sub)

    try:
        bot.delete_message(cid, mid)
    except:
        pass

    if ad.get('photo') and ad['photo']:
        bot.send_photo(cid, ad['photo'], caption=t, reply_markup=kb)
    else:
        bot.send_message(cid, t, reply_markup=kb)


def show_single(call, aid, back="menu"):
    cid = call.message.chat.id
    mid = call.message.id
    uid = call.from_user.id

    ad = get_ad(aid)
    if not ad or ad['status'] != 'active':
        bot.answer_callback_query(call.id, "❌ Не найдено", show_alert=True)
        return

    s = get_user(ad['user_id'])
    inc_views(aid)
    t = ad_card(ad, s)

    faved = is_fav(uid, aid)
    ft = "💔 Убрать" if faved else "❤️ Сохранить"
    fd = f"uf_{aid}" if faved else f"af_{aid}"

    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton(ft, callback_data=fd),
           InlineKeyboardButton("✉️ Написать", callback_data=f"ct_{aid}"))
    kb.row(InlineKeyboardButton("🔙 Назад", callback_data=back),
           InlineKeyboardButton("🏠 Меню", callback_data="menu"))

    try:
        bot.delete_message(cid, mid)
    except:
        pass

    if ad.get('photo') and ad['photo']:
        bot.send_photo(cid, ad['photo'], caption=t, reply_markup=kb)
    else:
        bot.send_message(cid, t, reply_markup=kb)


def show_preview(cid, mid, uid):
    dd = get_d(uid)
    ci = CATEGORIES.get(dd.get('category',''), {})
    cn = ci.get('name', '?')
    si = SUBCATEGORIES.get(dd.get('category',''), {})
    sn = si.get(dd.get('subcategory',''), '?')
    hp = "✅" if dd.get('photo') else "❌"
    t = (
        f"👁 <b>ПРЕДПРОСМОТР</b>\n\n"
        f"📂 {cn} → {sn}\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"📛 <b>{dd.get('title','')}</b>\n"
        f"📝 {dd.get('description','')}\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"💰 {dd.get('price','')}\n"
        f"🌐 {dd.get('server','')}\n"
        f"📸 {hp}\n\n✅ <b>Опубликовать?</b>"
    )
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton("✅ Да!", callback_data="publish"),
           InlineKeyboardButton("❌ Нет", callback_data="cancel"))
    safe_edit(cid, mid, t, kb)


# ══════ TEXT ══════
@bot.message_handler(content_types=['text'])
def on_text(m):
    uid = m.from_user.id
    st = get_st(uid)

    if st == "nt":
        title = m.text.strip()
        if len(title) < 3:
            bot.send_message(uid, "⚠️ Минимум 3 символа!", reply_markup=kb_cancel())
            return
        set_st(uid, "nd", title=title[:100])
        bot.send_message(uid, f"✅ <b>{title[:100]}</b>\n\n📄 <b>Шаг 4/6:</b> Описание\n\nОпишите товар:", reply_markup=kb_cancel())

    elif st == "nd":
        desc = m.text.strip()
        if len(desc) < 10:
            bot.send_message(uid, "⚠️ Минимум 10 символов!", reply_markup=kb_cancel())
            return
        set_st(uid, "nprice", description=desc[:1000])
        bot.send_message(uid, "💰 <b>Шаг 5/6:</b> Цена\n\n<i>Пример: 500000$ или Договорная</i>", reply_markup=kb_cancel())

    elif st == "nprice":
        price = m.text.strip()[:50]
        set_st(uid, "nsrv", price=price)
        kb = InlineKeyboardMarkup(row_width=2)
        for i, s in enumerate(SERVERS):
            kb.add(InlineKeyboardButton(s, callback_data=f"nsrv_{i}"))
        kb.row(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
        bot.send_message(uid, f"✅ {price}\n\n🌐 <b>Шаг 6/6:</b> Сервер", reply_markup=kb)

    elif st == "search":
        q = m.text.strip()
        clr(uid)
        if len(q) < 2:
            bot.send_message(uid, "⚠️ Минимум 2 символа!", reply_markup=kb_back())
            return
        res = search_ads(q)
        if not res:
            bot.send_message(uid, f"🔍 <b>«{q}»</b>\n\n📭 Ничего не найдено.", reply_markup=kb_back())
        else:
            kb = InlineKeyboardMarkup(row_width=1)
            for a in res:
                em = CATEGORIES.get(a['category'],{}).get('emoji','📦')
                kb.add(InlineKeyboardButton(f"{em} {a['title'][:30]} — {a['price']}", callback_data=f"vs_{a['id']}"))
            kb.row(InlineKeyboardButton("🔍 Ещё", callback_data="search"),
                   InlineKeyboardButton("🏠 Меню", callback_data="menu"))
            bot.send_message(uid, f"🔍 <b>«{q}»</b> — найдено {len(res)}", reply_markup=kb)

    elif st == "ephone":
        update_user(uid, phone=m.text.strip()[:30])
        clr(uid)
        bot.send_message(uid, f"✅ Телефон: {m.text.strip()[:30]}", reply_markup=kb_menu())

    elif st == "report":
        dd = get_d(uid)
        aid = dd.get('rad')
        if aid: add_report(uid, aid, m.text.strip())
        clr(uid)
        bot.send_message(uid, "✅ <b>Жалоба отправлена!</b>", reply_markup=kb_menu())

    elif m.text.startswith("/ban ") and uid in ADMINS:
        try:
            tid = int(m.text.split()[1])
            update_user(tid, is_banned=1)
            bot.reply_to(m, f"🚫 {tid} забанен.")
        except: bot.reply_to(m, "⚠️ /ban user_id")

    elif m.text.startswith("/unban ") and uid in ADMINS:
        try:
            tid = int(m.text.split()[1])
            update_user(tid, is_banned=0)
            bot.reply_to(m, f"✅ {tid} разбанен.")
        except: bot.reply_to(m, "⚠️ /unban user_id")


@bot.message_handler(content_types=['photo'])
def on_photo(m):
    uid = m.from_user.id
    if get_st(uid) == "np":
        pid = m.photo[-1].file_id
        set_st(uid, "nconf", photo=pid)
        kb = InlineKeyboardMarkup()
        kb.row(InlineKeyboardButton("✅ Да!", callback_data="publish"),
               InlineKeyboardButton("❌ Нет", callback_data="cancel"))
        dd = get_d(uid)
        ci = CATEGORIES.get(dd.get('category',''), {})
        cn = ci.get('name', '?')
        si = SUBCATEGORIES.get(dd.get('category',''), {})
        sn = si.get(dd.get('subcategory',''), '?')
        t = (
            f"👁 <b>ПРЕДПРОСМОТР</b>\n\n"
            f"📂 {cn} → {sn}\n"
            f"📛 <b>{dd.get('title','')}</b>\n"
            f"📝 {dd.get('description','')}\n"
            f"💰 {dd.get('price','')}\n"
            f"🌐 {dd.get('server','')}\n"
            f"📸 ✅\n\n✅ <b>Опубликовать?</b>"
        )
        bot.send_message(uid, t, reply_markup=kb)


# ══════ RUN ══════
if __name__ == "__main__":
    init_db()
    print("🏪 GrandMarket Bot запущен!")
    bot.infinity_polling(skip_pending=True)
