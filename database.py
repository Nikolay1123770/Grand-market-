import sqlite3
import time
import threading

DB = "grandmarket.db"
_lock = threading.Lock()

def get_db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with _lock:
        c = get_db()
        c.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT DEFAULT '',
            full_name TEXT DEFAULT '', phone TEXT DEFAULT '',
            server TEXT DEFAULT '', rating REAL DEFAULT 5.0,
            deals INTEGER DEFAULT 0, is_banned INTEGER DEFAULT 0,
            is_vip INTEGER DEFAULT 0, reg_at INTEGER DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS ads (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
            category TEXT, subcategory TEXT, title TEXT,
            description TEXT, price TEXT, server TEXT,
            photo TEXT DEFAULT '', status TEXT DEFAULT 'active',
            views INTEGER DEFAULT 0, created_at INTEGER DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, ad_id INTEGER, UNIQUE(user_id, ad_id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT, from_id INTEGER,
            ad_id INTEGER, reason TEXT, status TEXT DEFAULT 'pending',
            created_at INTEGER DEFAULT 0)""")
        c.commit()
        c.close()

def add_user(uid, uname, fname):
    with _lock:
        c = get_db()
        c.execute("INSERT OR IGNORE INTO users (user_id,username,full_name,reg_at) VALUES (?,?,?,?)",
                  (uid, uname or '', fname or '', int(time.time())))
        c.execute("UPDATE users SET username=?, full_name=? WHERE user_id=?",
                  (uname or '', fname or '', uid))
        c.commit(); c.close()

def get_user(uid):
    c = get_db()
    r = c.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()
    c.close()
    return dict(r) if r else None

def update_user(uid, **kw):
    with _lock:
        c = get_db()
        for k, v in kw.items():
            c.execute(f"UPDATE users SET {k}=? WHERE user_id=?", (v, uid))
        c.commit(); c.close()

def is_banned(uid):
    u = get_user(uid)
    return u and u['is_banned'] == 1

def count_users():
    c = get_db()
    r = c.execute("SELECT COUNT(*) FROM users").fetchone()
    c.close()
    return r[0]

def create_ad(uid, cat, sub, title, desc, price, srv, photo=''):
    with _lock:
        c = get_db()
        cur = c.execute("""INSERT INTO ads (user_id,category,subcategory,title,
            description,price,server,photo,created_at) VALUES (?,?,?,?,?,?,?,?,?)""",
            (uid, cat, sub, title, desc, price, srv, photo, int(time.time())))
        aid = cur.lastrowid
        c.commit(); c.close()
        return aid

def get_ad(aid):
    c = get_db()
    r = c.execute("SELECT * FROM ads WHERE id=?", (aid,)).fetchone()
    c.close()
    return dict(r) if r else None

def get_ads_cat(cat, off=0, lim=1):
    c = get_db()
    rows = c.execute("SELECT * FROM ads WHERE category=? AND status='active' ORDER BY created_at DESC LIMIT ? OFFSET ?",
                     (cat, lim, off)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def get_ads_subcat(cat, sub, off=0, lim=1):
    c = get_db()
    rows = c.execute("SELECT * FROM ads WHERE category=? AND subcategory=? AND status='active' ORDER BY created_at DESC LIMIT ? OFFSET ?",
                     (cat, sub, lim, off)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def count_cat(cat):
    c = get_db()
    r = c.execute("SELECT COUNT(*) FROM ads WHERE category=? AND status='active'", (cat,)).fetchone()
    c.close()
    return r[0]

def count_subcat(cat, sub):
    c = get_db()
    r = c.execute("SELECT COUNT(*) FROM ads WHERE category=? AND subcategory=? AND status='active'", (cat, sub)).fetchone()
    c.close()
    return r[0]

def count_user_ads(uid):
    c = get_db()
    r = c.execute("SELECT COUNT(*) FROM ads WHERE user_id=? AND status='active'", (uid,)).fetchone()
    c.close()
    return r[0]

def get_user_ads(uid):
    c = get_db()
    rows = c.execute("SELECT * FROM ads WHERE user_id=? ORDER BY created_at DESC", (uid,)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def delete_ad(aid):
    with _lock:
        c = get_db()
        c.execute("UPDATE ads SET status='deleted' WHERE id=?", (aid,))
        c.commit(); c.close()

def set_status(aid, st):
    with _lock:
        c = get_db()
        c.execute("UPDATE ads SET status=? WHERE id=?", (st, aid))
        c.commit(); c.close()

def inc_views(aid):
    with _lock:
        c = get_db()
        c.execute("UPDATE ads SET views=views+1 WHERE id=?", (aid,))
        c.commit(); c.close()

def search_ads(q):
    c = get_db()
    s = f"%{q}%"
    rows = c.execute("SELECT * FROM ads WHERE status='active' AND (title LIKE ? OR description LIKE ?) ORDER BY created_at DESC LIMIT 20",
                     (s, s)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def total_ads():
    c = get_db()
    r = c.execute("SELECT COUNT(*) FROM ads WHERE status='active'").fetchone()
    c.close()
    return r[0]

def add_fav(uid, aid):
    with _lock:
        c = get_db()
        try:
            c.execute("INSERT INTO favorites (user_id,ad_id) VALUES (?,?)", (uid, aid))
            c.commit(); c.close(); return True
        except sqlite3.IntegrityError:
            c.close(); return False

def remove_fav(uid, aid):
    with _lock:
        c = get_db()
        c.execute("DELETE FROM favorites WHERE user_id=? AND ad_id=?", (uid, aid))
        c.commit(); c.close()

def is_fav(uid, aid):
    c = get_db()
    r = c.execute("SELECT 1 FROM favorites WHERE user_id=? AND ad_id=?", (uid, aid)).fetchone()
    c.close()
    return r is not None

def get_favs(uid):
    c = get_db()
    rows = c.execute("SELECT ads.* FROM favorites JOIN ads ON favorites.ad_id=ads.id WHERE favorites.user_id=? AND ads.status='active'",
                     (uid,)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def count_favs(uid):
    c = get_db()
    r = c.execute("SELECT COUNT(*) FROM favorites WHERE user_id=?", (uid,)).fetchone()
    c.close()
    return r[0]

def add_report(fid, aid, reason):
    with _lock:
        c = get_db()
        c.execute("INSERT INTO reports (from_id,ad_id,reason,created_at) VALUES (?,?,?,?)",
                  (fid, aid, reason, int(time.time())))
        c.commit(); c.close()

def get_reports():
    c = get_db()
    rows = c.execute("SELECT * FROM reports WHERE status='pending' ORDER BY created_at DESC").fetchall()
    c.close()
    return [dict(r) for r in rows]
