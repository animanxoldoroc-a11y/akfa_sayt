# -*- coding: utf-8 -*-
"""
AKFA ROM — eshik, deraza va rom sotish sayti
BITTA FAYL: Flask + SQLite | Railway'ga tayyor
Ishga tushirish:  pip install flask gunicorn  ->  python akfa_sayt.py
"""
import os
import re
import sqlite3
import secrets
import base64
from datetime import datetime, timedelta
from functools import wraps

import jinja2
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, g, abort, Response)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Railway'da persistent volume bo'lsa: DATA_DIR=/data qilib qo'ying
# MUHIM: agar Railway'da "Volume" ulanmagan bo'lsa, konteyner fayl tizimi
# har safar qayta ishga tushganda (deploy/restart) TOZALANADI — bu esa
# akkauntlar, buyurtmalar va rasmlarning "yo'qolib qolishi"ga sabab bo'ladi.
# Shu sababli Railway'da albatta Volume yarating va uni /data ga ulab,
# muhit o'zgaruvchisi sifatida DATA_DIR=/data qo'ying.
DATA_DIR = os.environ.get("DATA_DIR", BASE_DIR)
DB_PATH = os.path.join(DATA_DIR, "akfa.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}

os.makedirs(UPLOAD_DIR, exist_ok=True)



# ──────────────────────── SHABLONLAR VA CSS (bitta faylda) ────────────────────────
CSS = r"""
/* ============================================================
   AKFA ROM — dizayn tizimi
   Palitra: chuqur profil-ko'k, alyumin kulrang, mis aksent
   Shrift: Unbounded (sarlavha) + Manrope (matn)
   Imzo element: "profil ramka" — alyumin profil kesimiga
   o'xshash ikki qavatli ramkali kartalar
   ============================================================ */

:root {
  --ink: #14212b;
  --steel: #0e3a57;
  --steel-2: #16506f;
  --sky: #dce9f2;
  --bg: #f2f5f7;
  --alu: #9daab4;
  --alu-light: #cfd8de;
  --copper: #e8641b;
  --copper-dark: #c94f0d;
  --white: #ffffff;
  --ok: #1d8a4e;
  --err: #c62f2f;
  --radius: 14px;
  --frame: 0 0 0 1px var(--alu-light), inset 0 0 0 4px var(--white),
           inset 0 0 0 5px var(--alu-light);
  --shadow: 0 10px 30px rgba(14, 58, 87, 0.10);
  font-size: 16px;
}

* { margin: 0; padding: 0; box-sizing: border-box; }

html { scroll-behavior: smooth; }
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after { animation: none !important; transition: none !important; }
}

body {
  font-family: "Manrope", system-ui, sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
  -webkit-tap-highlight-color: transparent;
}

h1, h2, h3, .display {
  font-family: "Unbounded", "Manrope", sans-serif;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: -0.01em;
}

a { color: var(--steel); text-decoration: none; }
a:hover { color: var(--copper); }
img { max-width: 100%; display: block; }

.container { width: min(1160px, 92%); margin: 0 auto; }

:focus-visible {
  outline: 3px solid var(--copper);
  outline-offset: 2px;
  border-radius: 4px;
}

/* ─────────── Navbar ─────────── */
.nav {
  position: sticky; top: 0; z-index: 50;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--alu-light);
}
.nav-inner {
  display: flex; align-items: center; gap: 1.4rem;
  padding: 0.8rem 0;
}
.brand {
  display: flex; align-items: center; gap: 0.6rem;
  font-family: "Unbounded", sans-serif;
  font-weight: 700; font-size: 1.05rem; color: var(--steel);
  white-space: nowrap;
}
.brand-mark {
  width: 30px; height: 30px; flex: none;
  border: 3px solid var(--steel);
  box-shadow: inset 0 0 0 3px var(--white), inset 0 0 0 6px var(--copper);
  border-radius: 6px;
}
.nav-links { display: flex; gap: 1.2rem; margin-left: auto; align-items: center; flex-wrap: wrap; }
.nav-links a { font-weight: 600; font-size: 0.95rem; }
.nav-phone {
  font-weight: 800; color: var(--copper);
  border: 2px solid var(--copper); border-radius: 999px;
  padding: 0.35rem 0.9rem; font-size: 0.9rem;
}
.nav-phone:hover { background: var(--copper); color: #fff; }

.nav-toggle { display: none; }

/* ─────────── Tugmalar ─────────── */
.btn {
  display: inline-flex; align-items: center; gap: 0.5rem;
  font-family: "Manrope", sans-serif;
  font-weight: 800; font-size: 0.95rem;
  padding: 0.75rem 1.5rem; border-radius: 10px;
  border: none; cursor: pointer; transition: transform 0.15s, box-shadow 0.15s;
}
.btn:active { transform: translateY(1px); }
.btn-copper { background: var(--copper); color: #fff; }
.btn-copper:hover { background: var(--copper-dark); color: #fff; box-shadow: 0 6px 18px rgba(232,100,27,.35); }
.btn-steel { background: var(--steel); color: #fff; }
.btn-steel:hover { background: var(--steel-2); color: #fff; }
.btn-ghost { background: transparent; color: var(--steel); border: 2px solid var(--alu-light); }
.btn-ghost:hover { border-color: var(--steel); }
.btn-sm { padding: 0.4rem 0.9rem; font-size: 0.85rem; border-radius: 8px; }
.btn-danger { background: var(--err); color: #fff; }
.btn-danger:hover { background: #a32222; color: #fff; }

/* ─────────── Hero ─────────── */
.hero {
  background: linear-gradient(160deg, var(--steel) 0%, #0a2c44 60%, #071f31 100%);
  color: #eaf2f8; overflow: hidden; position: relative;
}
.hero-inner {
  display: grid; grid-template-columns: 1.15fr 0.85fr;
  gap: 3rem; align-items: center; padding: 4.5rem 0 5rem;
}
.hero-eyebrow {
  display: inline-block; font-weight: 800; font-size: 0.8rem;
  letter-spacing: 0.14em; text-transform: uppercase;
  color: var(--copper); margin-bottom: 1rem;
}
.hero h1 { font-size: clamp(1.8rem, 4vw, 3rem); color: #fff; margin-bottom: 1.1rem; }
.hero p { color: #b9cddd; max-width: 46ch; margin-bottom: 1.8rem; font-size: 1.05rem; }
.hero-actions { display: flex; gap: 0.9rem; flex-wrap: wrap; }

/* CSS-da qurilgan deraza — imzo element */
.window {
  aspect-ratio: 4 / 5; max-width: 360px; margin-left: auto;
  border: 12px solid #d7dee4;
  border-radius: 8px;
  box-shadow: inset 0 0 0 4px #9daab4, 0 24px 60px rgba(0,0,0,.35);
  background: linear-gradient(180deg, #8ec3e6 0%, #cfe6f5 55%, #f3c98b 100%);
  display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1.2fr 1fr;
  gap: 10px; padding: 10px; position: relative;
  animation: windowGlow 6s ease-in-out infinite alternate;
}
.window > span {
  border: 4px solid #d7dee4; border-radius: 3px;
  box-shadow: inset 0 0 0 2px #9daab4;
  background: linear-gradient(115deg, rgba(255,255,255,.55) 0%, rgba(255,255,255,0) 30%);
}
@keyframes windowGlow {
  from { filter: brightness(1); }
  to   { filter: brightness(1.08); }
}

/* ─────────── Bo'limlar ─────────── */
.section { padding: 4rem 0; }
.section-head { display: flex; align-items: end; justify-content: space-between; gap: 1rem; margin-bottom: 2rem; flex-wrap: wrap; }
.section-head h2 { font-size: clamp(1.4rem, 3vw, 2rem); color: var(--steel); }
.section-head .sub { color: var(--alu); font-weight: 600; }

/* ─────────── Profil-ramka kartalar (imzo) ─────────── */
.grid { display: grid; gap: 1.4rem; }
.grid-3 { grid-template-columns: repeat(3, 1fr); }
.grid-2 { grid-template-columns: repeat(2, 1fr); }

.card {
  background: var(--white); border-radius: var(--radius);
  box-shadow: var(--frame);
  padding: 1.4rem; transition: transform 0.2s, box-shadow 0.2s;
  display: flex; flex-direction: column; gap: 0.6rem;
}
.card:hover { transform: translateY(-4px); box-shadow: var(--frame), var(--shadow); }
.card h3 { font-size: 1.02rem; color: var(--steel); }
.card .desc { color: #55636e; font-size: 0.93rem; flex: 1; }
.card-img {
  height: 170px; border-radius: 8px; overflow: hidden;
  background: linear-gradient(135deg, var(--sky), var(--alu-light));
  display: flex; align-items: center; justify-content: center;
  margin: -0.4rem -0.4rem 0.4rem;
  box-shadow: inset 0 0 0 3px var(--white), inset 0 0 0 4px var(--alu-light);
}
.card-img img { width: 100%; height: 100%; object-fit: cover; }
.card-img .ph { font-size: 2.4rem; opacity: 0.5; }
.price-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-top: 0.3rem; }
.price { font-weight: 800; color: var(--copper); font-size: 1.1rem; }
.price small { color: var(--alu); font-weight: 600; }

.tag {
  display: inline-block; font-size: 0.75rem; font-weight: 800;
  text-transform: uppercase; letter-spacing: 0.08em;
  background: var(--sky); color: var(--steel);
  padding: 0.2rem 0.6rem; border-radius: 999px; width: fit-content;
}

/* Kategoriya plitalari */
.cat-tile {
  position: relative; overflow: hidden;
  background: var(--steel); color: #fff; border-radius: var(--radius);
  padding: 2rem 1.6rem; min-height: 150px;
  display: flex; flex-direction: column; justify-content: end; gap: 0.3rem;
  box-shadow: inset 0 0 0 4px rgba(255,255,255,.12);
  transition: transform .2s;
}
.cat-tile:hover { transform: translateY(-4px); color: #fff; }
.cat-tile h3 { color: #fff; font-size: 1.2rem; }
.cat-tile .count { color: var(--sky); font-weight: 700; font-size: 0.9rem; }
.cat-tile::after {
  content: ""; position: absolute; right: -20px; top: -20px;
  width: 110px; height: 110px; border: 10px solid rgba(255,255,255,.14);
  border-radius: 12px; box-shadow: inset 0 0 0 8px rgba(255,255,255,.07);
}

/* ─────────── Formalar ─────────── */
.form-card {
  background: var(--white); border-radius: var(--radius);
  box-shadow: var(--frame); padding: 2rem; max-width: 520px; margin: 0 auto;
}
.form-wide { max-width: 720px; }
label { font-weight: 700; font-size: 0.9rem; display: block; margin-bottom: 0.35rem; color: var(--steel); }
label .opt { color: var(--alu); font-weight: 600; }
input, select, textarea {
  width: 100%; font: inherit; padding: 0.7rem 0.9rem;
  border: 2px solid var(--alu-light); border-radius: 10px;
  background: #fbfcfd; margin-bottom: 1rem; color: var(--ink);
}
input:focus, select:focus, textarea:focus { border-color: var(--steel); outline: none; }
textarea { resize: vertical; min-height: 90px; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.checkbox-row { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem; }
.checkbox-row input { width: auto; margin: 0; }

/* Rang tanlash */
.color-picks { display: flex; gap: 0.6rem; flex-wrap: wrap; margin-bottom: 1rem; }
.color-pick { position: relative; }
.color-pick input { position: absolute; opacity: 0; width: 100%; height: 100%; margin: 0; cursor: pointer; }
.color-pick .swatch {
  display: flex; align-items: center; gap: 0.45rem;
  border: 2px solid var(--alu-light); border-radius: 999px;
  padding: 0.3rem 0.8rem 0.3rem 0.35rem; font-size: 0.85rem; font-weight: 700;
}
.color-pick input:checked + .swatch { border-color: var(--copper); background: #fff4ec; }
.swatch i {
  width: 20px; height: 20px; border-radius: 50%;
  border: 1px solid rgba(0,0,0,.15); display: inline-block;
}

/* ─────────── Flash xabarlar ─────────── */
.flash-wrap { position: fixed; top: 70px; right: 16px; z-index: 100; display: flex; flex-direction: column; gap: 0.5rem; }
.flash {
  background: var(--white); border-radius: 10px; padding: 0.8rem 1.1rem;
  box-shadow: var(--shadow); font-weight: 700; font-size: 0.92rem;
  border-left: 5px solid var(--steel); max-width: 320px;
  animation: slideIn 0.25s ease;
}
.flash.ok { border-color: var(--ok); }
.flash.error { border-color: var(--err); }
.flash.warn { border-color: var(--copper); }
@keyframes slideIn { from { transform: translateX(20px); opacity: 0; } to { transform: none; opacity: 1; } }

/* ─────────── Jadval ─────────── */
.table-wrap { overflow-x: auto; background: var(--white); border-radius: var(--radius); box-shadow: var(--frame); }
table { width: 100%; border-collapse: collapse; font-size: 0.92rem; min-width: 640px; }
th, td { text-align: left; padding: 0.8rem 1rem; border-bottom: 1px solid #edf1f4; vertical-align: middle; }
th { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--alu); background: #f8fafb; }
tr:last-child td { border-bottom: none; }

.status {
  display: inline-block; padding: 0.2rem 0.7rem; border-radius: 999px;
  font-size: 0.78rem; font-weight: 800;
}
.status.yangi { background: #fff4ec; color: var(--copper); }
.status.qabul { background: var(--sky); color: var(--steel); }
.status.jarayonda { background: #fdf3d7; color: #8a6d1d; }
.status.yetkazildi { background: #e2f5ea; color: var(--ok); }
.status.bekor { background: #fde7e7; color: var(--err); }

/* ─────────── Footer ─────────── */
.footer {
  margin-top: 4rem; background: var(--steel); color: #b9cddd;
  padding: 3rem 0 2rem;
}
.footer-grid { display: grid; grid-template-columns: 1.4fr 1fr 1fr; gap: 2rem; }
.footer h4 { color: #fff; font-family: "Unbounded", sans-serif; font-size: 0.95rem; margin-bottom: 0.8rem; }
.footer a { color: var(--sky); display: block; margin-bottom: 0.45rem; font-weight: 600; }
.footer a:hover { color: var(--copper); }
.footer-bottom { border-top: 1px solid rgba(255,255,255,.15); margin-top: 2rem; padding-top: 1.2rem; font-size: 0.85rem; }

/* ─────────── Delivery / info bloklar ─────────── */
.info-strip {
  background: var(--white); border-radius: var(--radius); box-shadow: var(--frame);
  padding: 2rem; display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.6rem;
}
.info-strip .item h3 { font-size: 0.98rem; color: var(--steel); margin-bottom: 0.3rem; }
.info-strip .item p { font-size: 0.9rem; color: #55636e; }
.info-strip .num {
  font-family: "Unbounded", sans-serif; color: var(--copper);
  font-size: 1.4rem; margin-bottom: 0.4rem;
}

/* ============================================================
   ADMIN PANEL
   ============================================================ */
.admin-layout { display: grid; grid-template-columns: 240px 1fr; min-height: 100vh; }
.admin-side {
  background: var(--ink); color: #c8d4dd; padding: 1.4rem 1rem;
  display: flex; flex-direction: column; gap: 0.2rem;
  position: sticky; top: 0; height: 100vh; overflow-y: auto;
}
.admin-side .brand { color: #fff; margin-bottom: 1.4rem; font-size: 0.95rem; }
.admin-side .brand-mark { border-color: var(--copper); box-shadow: inset 0 0 0 3px var(--ink), inset 0 0 0 6px #fff; }
.admin-side a {
  color: #c8d4dd; font-weight: 700; font-size: 0.92rem;
  padding: 0.6rem 0.8rem; border-radius: 8px; display: flex; gap: 0.6rem; align-items: center;
}
.admin-side a:hover { background: rgba(255,255,255,.08); color: #fff; }
.admin-side a.active { background: var(--copper); color: #fff; }
.admin-side .spacer { flex: 1; }
.admin-main { padding: 2rem clamp(1rem, 3vw, 2.5rem); }
.admin-main h1 { font-size: 1.5rem; color: var(--steel); margin-bottom: 1.6rem; }

.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.2rem; margin-bottom: 2rem; }
.stat {
  background: var(--white); border-radius: var(--radius); box-shadow: var(--frame);
  padding: 1.2rem 1.4rem;
}
.stat .label { font-size: 0.78rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.07em; color: var(--alu); }
.stat .value { font-family: "Unbounded", sans-serif; font-size: 1.5rem; color: var(--steel); margin-top: 0.2rem; }
.stat.kirim .value { color: var(--ok); }
.stat.chiqim .value { color: var(--err); }
.stat.balans .value { color: var(--copper); }

.filter-row { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1.4rem; }
.filter-row a {
  padding: 0.35rem 0.9rem; border-radius: 999px; font-weight: 700; font-size: 0.85rem;
  border: 2px solid var(--alu-light); color: var(--steel);
}
.filter-row a.active { background: var(--steel); border-color: var(--steel); color: #fff; }

.inline-form { display: inline; }
.mini-select { width: auto; margin: 0; padding: 0.35rem 0.6rem; font-size: 0.85rem; }

/* ─────────── Responsiv ─────────── */
@media (max-width: 980px) {
  .grid-3 { grid-template-columns: repeat(2, 1fr); }
  .hero-inner { grid-template-columns: 1fr; padding: 3rem 0; }
  .window { margin: 0 auto; max-width: 300px; }
  .footer-grid, .info-strip { grid-template-columns: 1fr; }
  .stat-grid { grid-template-columns: repeat(2, 1fr); }
  .admin-layout { grid-template-columns: 1fr; }
  .admin-side { position: static; height: auto; flex-direction: row; flex-wrap: wrap; }
  .admin-side .brand { width: 100%; margin-bottom: 0.6rem; }
  .admin-side .spacer { display: none; }
}
@media (max-width: 640px) {
  .grid-3, .grid-2, .form-row { grid-template-columns: 1fr; }
  .nav-links { gap: 0.7rem; font-size: 0.88rem; }
  .stat-grid { grid-template-columns: 1fr; }
  .card-img { height: 150px; }
  .hero-actions .btn { flex: 1; justify-content: center; }
}

/* ============================================================
   YANGI: mobil menyu, chegirma, qidiruv, suzuvchi tugmalar
   ============================================================ */

/* Hamburger menyu (checkbox usuli — JS'siz ishlaydi) */
.nav-check { display: none; }
.nav-toggle {
  display: none; cursor: pointer; margin-left: auto;
  width: 40px; height: 34px; border: 2px solid var(--alu-light);
  border-radius: 8px; flex-direction: column; justify-content: center;
  align-items: center; gap: 5px;
}
.nav-toggle span {
  display: block; width: 20px; height: 3px; border-radius: 3px;
  background: var(--steel); transition: transform .2s, opacity .2s;
}

/* Chegirma belgisi va eski narx */
.card-img { position: relative; }
.discount-badge {
  position: absolute; top: 8px; left: 8px; z-index: 2;
  background: var(--copper); color: #fff;
  font-weight: 800; font-size: 0.85rem;
  padding: 0.25rem 0.65rem; border-radius: 999px;
  box-shadow: 0 4px 12px rgba(232,100,27,.4);
}
.old-price {
  color: var(--alu); text-decoration: line-through;
  font-weight: 700; font-size: 0.88rem; margin-right: 0.35rem;
}

/* Qidiruv paneli */
.search-bar { display: flex; gap: 0.6rem; margin-bottom: 1.4rem; max-width: 480px; }
.search-bar input { margin: 0; flex: 1; }
.search-bar .btn { flex: none; }

/* Suzuvchi qo'ng'iroq/telegram tugmalari (faqat mobilda) */
.fab-wrap {
  position: fixed; right: 14px; bottom: 14px; z-index: 60;
  display: none; flex-direction: column; gap: 0.6rem;
}
.fab {
  width: 52px; height: 52px; border-radius: 50%;
  display: grid; place-items: center; font-size: 1.4rem;
  background: var(--copper); color: #fff;
  box-shadow: 0 8px 24px rgba(232,100,27,.45);
  animation: fabPulse 2.4s ease-in-out infinite;
}
.fab.tg { background: #2a9dd6; box-shadow: 0 8px 24px rgba(42,157,214,.45); animation: none; }
.fab:hover { color: #fff; }
@keyframes fabPulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.07); }
}

/* Bekor qilish tugmasi kichik variant allaqachon bor (.btn-danger .btn-sm) */

/* Footer manzil/ish vaqti qatori */
.footer .meta { font-size: 0.88rem; color: var(--sky); margin-bottom: 0.45rem; font-weight: 600; }

/* ID belgisi */
.id-chip {
  display: inline-block; font-weight: 800; font-size: 0.8rem;
  background: var(--sky); color: var(--steel);
  padding: 0.15rem 0.6rem; border-radius: 999px;
}

/* Bildirishnoma qo'ng'iroq belgisi */
.notif-bell { position: relative; display: inline-flex; align-items: center; gap: 0.3rem; }
.notif-badge {
  position: absolute; top: -6px; right: -12px; background: var(--copper); color: #fff;
  font-size: 0.68rem; font-weight: 800; min-width: 18px; height: 18px; border-radius: 999px;
  display: inline-flex; align-items: center; justify-content: center; padding: 0 4px;
}
.notif-list { display: flex; flex-direction: column; gap: 0.7rem; }
.notif-item {
  background: var(--white); border-radius: 10px; box-shadow: var(--frame);
  padding: 0.9rem 1.1rem;
}
.notif-item.unread { box-shadow: 0 0 0 2px var(--copper), var(--frame); }
.notif-item .txt { font-size: 0.92rem; }
.notif-item .time { font-size: 0.78rem; color: var(--alu); margin-top: 0.25rem; }

/* ─── Mobil moslashuv ─── */
@media (max-width: 860px) {
  .nav-toggle { display: flex; }
  .nav-links {
    display: none; position: absolute; top: 100%; left: 0; right: 0;
    background: var(--white); border-bottom: 1px solid var(--alu-light);
    flex-direction: column; align-items: stretch; gap: 0;
    padding: 0.5rem 4%; box-shadow: var(--shadow);
  }
  .nav-links a { padding: 0.9rem 0.4rem; border-bottom: 1px solid #eef2f5; }
  .nav-links a:last-child { border-bottom: none; }
  .nav-phone { border: none; padding: 0.9rem 0.4rem; text-align: left; border-radius: 0; }
  .nav-phone:hover { background: none; color: var(--copper-dark); }
  .nav-check:checked ~ .nav-links { display: flex; }
  .nav-check:checked ~ .nav-toggle span:nth-child(1) { transform: translateY(8px) rotate(45deg); }
  .nav-check:checked ~ .nav-toggle span:nth-child(2) { opacity: 0; }
  .nav-check:checked ~ .nav-toggle span:nth-child(3) { transform: translateY(-8px) rotate(-45deg); }
  .nav-inner { position: relative; }

  .fab-wrap { display: flex; }
  .notif-badge { top: -4px; right: -8px; }

  .hero { padding-bottom: 0.5rem; }
  .hero h1 { font-size: 1.55rem; }
  .section { padding: 2.6rem 0; }
  .form-card { padding: 1.4rem; }
  .admin-main { padding: 1.2rem 4%; }
  table { font-size: 0.85rem; }
  th, td { padding: 0.6rem 0.7rem; }
  input, select, textarea, .btn { font-size: 1rem; }
  .btn { padding: 0.85rem 1.4rem; }
}

"""
TEMPLATES = {}

TEMPLATES['404.html'] = r"""
{% extends "base.html" %}
{% block title %}Topilmadi{% endblock %}
{% block content %}
<section class="section">
  <div class="container" style="text-align:center;padding:4rem 0">
    <h1 style="font-size:4rem;color:var(--alu)">404</h1>
    <p style="margin:1rem 0 1.6rem">Sahifa topilmadi.</p>
    <a class="btn btn-steel" href="{{ url_for('index') }}">Bosh sahifaga qaytish</a>
  </div>
</section>
{% endblock %}
"""

TEMPLATES['base.html'] = r"""
<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{% block title %}{{ S.site_name }}{% endblock %} — {{ S.site_name }}</title>
  <meta name="description" content="{{ S.tagline }}">
  <meta name="keywords" content="{{ S.site_name }}, akfa rom, akfa eshik, akfa deraza, alyumin profil, eshik, deraza, rom">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{{ request.url_root }}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{{ S.site_name }}">
  <meta property="og:title" content="{{ S.site_name }} — {{ S.tagline }}">
  <meta property="og:description" content="{{ S.about }}">
  <meta property="og:url" content="{{ request.url }}">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{{ S.site_name }}">
  <meta name="twitter:description" content="{{ S.tagline }}">
  <script type="application/ld+json">
  {"@context":"https://schema.org","@type":"HomeAndConstructionBusiness","name":{{ S.site_name | tojson }},"telephone":{{ S.phone1 | tojson }},"address":{"@type":"PostalAddress","streetAddress":{{ S.address | tojson }}},"openingHours":{{ S.work_hours | tojson }},"url":{{ request.url_root | tojson }}}
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@500;600;700&family=Manrope:wght@500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{{ url_for('css') }}">
</head>
<body>

<nav class="nav">
  <div class="container nav-inner">
    <a href="{{ url_for('index') }}" class="brand">
      <span class="brand-mark"></span>{{ S.site_name }}
    </a>
    <input type="checkbox" id="nav-check" class="nav-check">
    <label for="nav-check" class="nav-toggle" aria-label="Menyu">
      <span></span><span></span><span></span>
    </label>
    <div class="nav-links">
      <a href="{{ url_for('products_page') }}">Mahsulotlar</a>
      <a href="{{ url_for('services_page') }}">Xizmatlar</a>
      <a href="{{ url_for('delivery_page') }}">Yetkazib berish</a>
      {% if current_user %}
        <a href="{{ url_for('notifications_page') }}" class="notif-bell">🔔 Bildirishnoma{% if unread_user_count %}<span class="notif-badge">{{ unread_user_count }}</span>{% endif %}</a>
        <a href="{{ url_for('profile') }}">👤 {{ current_user.first_name }}</a>
        <a href="{{ url_for('logout') }}" title="Chiqish">Chiqish</a>
      {% else %}
        <a href="{{ url_for('login') }}">Kirish</a>
      {% endif %}
      <a class="nav-phone" href="tel:{{ S.phone1 | replace(' ', '') }}">{{ S.phone1 }}</a>
    </div>
  </div>
</nav>

<div class="flash-wrap">
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for cat, msg in messages %}
      <div class="flash {{ cat }}">{{ msg }}</div>
    {% endfor %}
  {% endwith %}
</div>

{% block content %}{% endblock %}

<!-- Suzuvchi tugmalar (mobilda) -->
<div class="fab-wrap">
  <a class="fab tg" href="{{ S.telegram1 }}" target="_blank" rel="noopener" aria-label="Telegram">✈️</a>
  <a class="fab" href="tel:{{ S.phone1 | replace(' ', '') }}" aria-label="Qo'ng'iroq qilish">📞</a>
</div>

<footer class="footer">
  <div class="container">
    <div class="footer-grid">
      <div>
        <h4>{{ S.site_name }}</h4>
        <p style="font-size:0.9rem; max-width:38ch">{{ S.about }}</p>
        <p class="meta" style="margin-top:0.9rem">📍 {{ S.address }}</p>
        <p class="meta">🕐 {{ S.work_hours }}</p>
      </div>
      <div>
        <h4>Bog'lanish</h4>
        <a href="tel:{{ S.phone1 | replace(' ', '') }}">📞 {{ S.phone1 }}</a>
        <a href="tel:{{ S.phone2 | replace(' ', '') }}">📞 {{ S.phone2 }}</a>
        <a href="{{ S.telegram1 }}" target="_blank" rel="noopener">✈️ Telegram (admin 1)</a>
        <a href="{{ S.telegram2 }}" target="_blank" rel="noopener">✈️ Telegram (admin 2)</a>
      </div>
      <div>
        <h4>Ijtimoiy tarmoqlar</h4>
        <a href="{{ S.telegram_channel }}" target="_blank" rel="noopener">📢 Telegram kanal</a>
        <a href="{{ S.instagram }}" target="_blank" rel="noopener">📷 Instagram</a>
        <a href="{{ url_for('delivery_page') }}">🚚 Yetkazib berish shartlari</a>
      </div>
    </div>
    <div class="footer-bottom" style="display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap">
      <span>© {{ S.site_name }} · Barcha huquqlar himoyalangan</span>
      <a href="{{ url_for('admin_login') }}" style="font-size:0.85rem;opacity:.75">🔐 Admin uchun</a>
    </div>
  </div>
</footer>

<script>
  setTimeout(() => {
    document.querySelectorAll('.flash').forEach(f => {
      f.style.transition = 'opacity .4s'; f.style.opacity = '0';
      setTimeout(() => f.remove(), 400);
    });
  }, 4000);
</script>
{% block scripts %}{% endblock %}
</body>
</html>
"""

TEMPLATES['delivery.html'] = r"""
{% extends "base.html" %}
{% block title %}Yetkazib berish{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <div class="section-head"><h2>Yetkazib berish shartlari</h2></div>
    <div class="form-card form-wide" style="margin:0">
      <p style="font-size:1.05rem;color:#41505c">{{ S.delivery_info }}</p>
      <hr style="border:none;border-top:1px solid var(--alu-light);margin:1.4rem 0">
      <h3 style="color:var(--steel);margin-bottom:0.6rem">Manzilimiz:</h3>
      <p>📍 {{ S.address }}<br>🕐 {{ S.work_hours }}</p>
      <hr style="border:none;border-top:1px solid var(--alu-light);margin:1.4rem 0">
      <h3 style="color:var(--steel);margin-bottom:0.6rem">Savollar bo'lsa, bog'laning:</h3>
      <p>📞 <a href="tel:{{ S.phone1 | replace(' ', '') }}">{{ S.phone1 }}</a> &nbsp;·&nbsp;
         📞 <a href="tel:{{ S.phone2 | replace(' ', '') }}">{{ S.phone2 }}</a></p>
      <p>✈️ <a href="{{ S.telegram1 }}" target="_blank" rel="noopener">Telegram admin 1</a> &nbsp;·&nbsp;
         ✈️ <a href="{{ S.telegram2 }}" target="_blank" rel="noopener">Telegram admin 2</a></p>
    </div>
  </div>
</section>
{% endblock %}
"""

TEMPLATES['index.html'] = r"""
{% extends "base.html" %}
{% block title %}Bosh sahifa{% endblock %}
{% block content %}

<header class="hero">
  <div class="container hero-inner">
    <div>
      <span class="hero-eyebrow">AKFA profillari · Kafolat bilan</span>
      <h1>{{ S.tagline }}</h1>
      <p>{{ S.about }}</p>
      <div class="hero-actions">
        <a class="btn btn-copper" href="{{ url_for('order') }}">Buyurtma berish</a>
        <a class="btn btn-ghost" style="color:#fff;border-color:rgba(255,255,255,.4)" href="tel:{{ S.phone1 | replace(' ', '') }}">📞 {{ S.phone1 }}</a>
      </div>
    </div>
    <div class="window" aria-hidden="true">
      <span></span><span></span><span></span><span></span>
    </div>
  </div>
</header>

<section class="section">
  <div class="container">
    <div class="section-head">
      <h2>Kategoriyalar</h2>
      <span class="sub">Rom · Eshik · Deraza</span>
    </div>
    <div class="grid grid-3">
      {% for key, name in CATEGORIES.items() %}
      <a class="cat-tile" href="{{ url_for('products_page', cat=key) }}">
        <h3>{{ name }}</h3>
        <span class="count">{{ counts[key] }} ta mahsulot →</span>
      </a>
      {% endfor %}
    </div>
  </div>
</section>

<section class="section" style="padding-top:0">
  <div class="container">
    <div class="section-head">
      <h2>So'nggi mahsulotlar</h2>
      <a href="{{ url_for('products_page') }}" class="btn btn-ghost btn-sm">Hammasini ko'rish</a>
    </div>
    <div class="grid grid-3">
      {% for p in products %}
      <div class="card">
        <div class="card-img">
          {% if p.discount %}<span class="discount-badge">−{{ p.discount }}%</span>{% endif %}
          {% if p.image_data %}<img src="{{ p.image_data }}" alt="{{ p.name }}">
          {% elif p.image %}<img src="{{ url_for('media', filename=p.image) }}" alt="{{ p.name }}">
          {% else %}<span class="ph">🪟</span>{% endif %}
        </div>
        <span class="tag">{{ CATEGORIES[p.category] }}</span>
        <h3>{{ p.name }}</h3>
        <p class="desc">{{ p.description }}</p>
        <div class="price-row">
          <span class="price">
            {% if p.discount %}<s class="old-price">{{ p.price | price }}</s>{% endif %}
            {{ eff(p) | price }} <small>so'm / {{ p.unit }}</small>
          </span>
          <a class="btn btn-steel btn-sm" href="{{ url_for('product_detail', pid=p.id) }}">Batafsil</a>
        </div>
      </div>
      {% endfor %}
    </div>
  </div>
</section>

<section class="section" style="padding-top:0">
  <div class="container">
    <div class="section-head">
      <h2>Texnik xizmatlar</h2>
      <a href="{{ url_for('services_page') }}" class="btn btn-ghost btn-sm">Barcha xizmatlar</a>
    </div>
    <div class="grid grid-3">
      {% for s in services %}
      <div class="card">
        <span class="tag">Xizmat</span>
        <h3>{{ s.name }}</h3>
        <p class="desc">{{ s.description }}</p>
        <div class="price-row">
          <span class="price">{% if s.price > 0 %}{{ s.price | price }} <small>so'm / {{ s.unit }}</small>{% else %}Bepul{% endif %}</span>
          <a class="btn btn-copper btn-sm" href="{{ url_for('order', kind='xizmat', item_id=s.id) }}">Buyurtma</a>
        </div>
      </div>
      {% endfor %}
    </div>
  </div>
</section>

<section class="section" style="padding-top:0">
  <div class="container">
    <div class="info-strip">
      <div class="item">
        <div class="num">01</div>
        <h3>Bepul o'lchash</h3>
        <p>Ustamiz manzilingizga borib, aniq o'lchamlarni oladi va narxni aytadi.</p>
      </div>
      <div class="item">
        <div class="num">02</div>
        <h3>Tayyorlash</h3>
        <p>AKFA profillaridan buyurtmangiz bo'yicha aniq o'lchamda tayyorlanadi.</p>
      </div>
      <div class="item">
        <div class="num">03</div>
        <h3>Yetkazish va o'rnatish</h3>
        <p>{{ S.delivery_info }}</p>
      </div>
    </div>
  </div>
</section>

{% endblock %}
"""

TEMPLATES['login.html'] = r"""
{% extends "base.html" %}
{% block title %}Kirish{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <form class="form-card" method="post">
      <h2 style="color:var(--steel);margin-bottom:0.4rem">Kirish</h2>
      <p style="color:#55636e;font-size:0.92rem;margin-bottom:1.4rem">
        Telefon raqamingiz va ismingizni kiriting — hisob avtomatik ochiladi va sizga shaxsiy ID beriladi.<br><strong>Avval shu raqamdan kirgan bo'lsangiz</strong> — o'sha hisobingizga kirasiz va barcha buyurtmalaringiz joyida turadi.
      </p>
      <label for="phone">Telefon raqam</label>
      <input id="phone" name="phone" type="tel" placeholder="+998 90 123 45 67" required
             autocomplete="tel" inputmode="tel">
      <div class="form-row">
        <div>
          <label for="first_name">Ism</label>
          <input id="first_name" name="first_name" placeholder="Abdulahad" required>
        </div>
        <div>
          <label for="last_name">Familiya <span class="opt">(ixtiyoriy)</span></label>
          <input id="last_name" name="last_name" placeholder="—">
        </div>
      </div>
      <button class="btn btn-copper" style="width:100%;justify-content:center">Kirish</button>
    </form>
  </div>
</section>
{% endblock %}
"""

TEMPLATES['order.html'] = r"""
{% extends "base.html" %}
{% block title %}Buyurtma berish{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <form class="form-card form-wide" method="post" style="margin:0 auto">
      <h2 style="color:var(--steel);margin-bottom:1.4rem">Buyurtma berish</h2>

      <label for="kind">Nima buyurtma qilasiz?</label>
      <select id="kind" name="kind" onchange="switchKind(this.value)">
        <option value="mahsulot" {{ 'selected' if kind == 'mahsulot' }}>Mahsulot (rom / eshik / deraza)</option>
        <option value="xizmat" {{ 'selected' if kind == 'xizmat' }}>Texnik xizmat</option>
      </select>

      <div id="wrap-mahsulot">
        <label for="sel-mahsulot">Mahsulot</label>
        <select id="sel-mahsulot" data-name="item_id" {{ 'name=item_id' if kind == 'mahsulot' }}>
          {% for p in products %}
          <option value="{{ p.id }}" data-price="{{ eff(p) }}" data-unit="{{ p.unit }}"
                  {{ 'selected' if kind == 'mahsulot' and item_id == p.id }}>
            [{{ CATEGORIES[p.category] }}] {{ p.name }} — {{ eff(p) | price }} so'm/{{ p.unit }}{% if p.discount %} (−{{ p.discount }}%){% endif %}
          </option>
          {% endfor %}
        </select>

        <label>Rang</label>
        <div class="color-picks">
          {% for c in colors %}
          <label class="color-pick">
            <input type="radio" name="color" value="{{ c.name }}" {{ 'checked' if loop.first }}>
            <span class="swatch"><i style="background:{{ c.hex }}"></i>{{ c.name }}</span>
          </label>
          {% endfor %}
        </div>
      </div>

      <div id="wrap-xizmat" style="display:none">
        <label for="sel-xizmat">Xizmat turi</label>
        <select id="sel-xizmat" data-name="item_id" {{ 'name=item_id' if kind == 'xizmat' }}>
          {% for s in services %}
          <option value="{{ s.id }}" data-price="{{ s.price }}" data-unit="{{ s.unit }}"
                  {{ 'selected' if kind == 'xizmat' and item_id == s.id }}>
            {{ s.name }} — {% if s.price > 0 %}{{ s.price | price }} so'm/{{ s.unit }}{% else %}bepul{% endif %}
          </option>
          {% endfor %}
        </select>
      </div>

      <div class="form-row">
        <div>
          <label for="quantity">Miqdor <span class="opt" id="unit-hint"></span></label>
          <input id="quantity" name="quantity" type="number" step="0.1" min="0.1" value="1" required>
        </div>
        <div>
          <label>Taxminiy summa</label>
          <input id="total-preview" readonly value="—" style="font-weight:800;color:var(--copper)">
        </div>
      </div>

      <label for="address">Manzil (yetkazib berish uchun) <span class="opt">— majburiy</span></label>
      <input id="address" name="address" placeholder="Shahar, tuman, ko'cha, uy" required>

      <label for="note">Izoh <span class="opt">(ixtiyoriy — o'lchamlar, istaklar)</span></label>
      <textarea id="note" name="note" placeholder="Masalan: deraza 1.5 x 1.8 m, 2-qavat"></textarea>

      <button class="btn btn-copper" style="width:100%;justify-content:center">Buyurtmani yuborish</button>
      <p style="font-size:0.85rem;color:var(--alu);margin-top:0.8rem;text-align:center">
        Buyurtmadan so'ng operatorimiz {{ current_user.phone }} raqamiga qo'ng'iroq qiladi.
      </p>
    </form>
  </div>
</section>
{% endblock %}

{% block scripts %}
<script>
function activeSelect() {
  const kind = document.getElementById('kind').value;
  return document.getElementById(kind === 'mahsulot' ? 'sel-mahsulot' : 'sel-xizmat');
}
function switchKind(kind) {
  document.getElementById('wrap-mahsulot').style.display = kind === 'mahsulot' ? '' : 'none';
  document.getElementById('wrap-xizmat').style.display = kind === 'xizmat' ? '' : 'none';
  document.getElementById('sel-mahsulot').toggleAttribute('name', kind === 'mahsulot');
  document.getElementById('sel-xizmat').toggleAttribute('name', kind === 'xizmat');
  if (kind === 'mahsulot') { document.getElementById('sel-mahsulot').setAttribute('name','item_id'); document.getElementById('sel-xizmat').removeAttribute('name'); }
  else { document.getElementById('sel-xizmat').setAttribute('name','item_id'); document.getElementById('sel-mahsulot').removeAttribute('name'); }
  updateTotal();
}
function updateTotal() {
  const sel = activeSelect();
  const opt = sel.options[sel.selectedIndex];
  if (!opt) return;
  const price = parseFloat(opt.dataset.price || 0);
  const qty = parseFloat(document.getElementById('quantity').value || 1);
  const total = Math.round(price * qty);
  document.getElementById('total-preview').value =
    total > 0 ? total.toLocaleString('ru-RU').replace(/,/g, ' ') + " so'm" : 'Bepul';
  document.getElementById('unit-hint').textContent = '(' + (opt.dataset.unit || 'dona') + ')';
}
document.getElementById('quantity').addEventListener('input', updateTotal);
document.getElementById('sel-mahsulot').addEventListener('change', updateTotal);
document.getElementById('sel-xizmat').addEventListener('change', updateTotal);
switchKind(document.getElementById('kind').value);
</script>
{% endblock %}
"""

TEMPLATES['product_detail.html'] = r"""
{% extends "base.html" %}
{% block title %}{{ p.name }}{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <div class="grid grid-2" style="align-items:start">
      <div class="card" style="padding:0.8rem">
        <div class="card-img" style="height:340px;margin:0">
          {% if p.discount %}<span class="discount-badge" style="font-size:1rem">−{{ p.discount }}% chegirma</span>{% endif %}
          {% if p.image_data %}<img src="{{ p.image_data }}" alt="{{ p.name }}">
          {% elif p.image %}<img src="{{ url_for('media', filename=p.image) }}" alt="{{ p.name }}">
          {% else %}<span class="ph" style="font-size:5rem">🪟</span>{% endif %}
        </div>
      </div>
      <div>
        <span class="tag">{{ CATEGORIES[p.category] }}</span>
        <h1 style="font-size:1.7rem;color:var(--steel);margin:0.6rem 0 1rem">{{ p.name }}</h1>
        <p style="color:#55636e;margin-bottom:1.4rem">{{ p.description }}</p>
        <div class="price" style="font-size:1.6rem;margin-bottom:1.4rem">
          {% if p.discount %}<s class="old-price" style="font-size:1.1rem">{{ p.price | price }}</s>{% endif %}
          {{ eff(p) | price }} <small>so'm / {{ p.unit }}</small>
        </div>

        <label>Mavjud ranglar</label>
        <div class="color-picks">
          {% for c in colors %}
          <span class="color-pick"><span class="swatch"><i style="background:{{ c.hex }}"></i>{{ c.name }}</span></span>
          {% endfor %}
        </div>

        <div class="hero-actions" style="margin-top:1.4rem">
          <a class="btn btn-copper" href="{{ url_for('order', kind='mahsulot', item_id=p.id) }}">Buyurtma berish</a>
          <a class="btn btn-ghost" href="tel:{{ S.phone1 | replace(' ', '') }}">📞 Qo'ng'iroq qilish</a>
        </div>
      </div>
    </div>
  </div>
</section>
{% endblock %}
"""

TEMPLATES['products.html'] = r"""
{% extends "base.html" %}
{% block title %}Mahsulotlar{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <div class="section-head">
      <h2>{% if cat %}{{ CATEGORIES[cat] }}{% else %}Barcha mahsulotlar{% endif %}</h2>
    </div>
    <div class="filter-row">
      <a href="{{ url_for('products_page') }}" class="{{ 'active' if not cat }}">Hammasi</a>
      {% for key, name in CATEGORIES.items() %}
        <a href="{{ url_for('products_page', cat=key) }}" class="{{ 'active' if cat == key }}">{{ name }}</a>
      {% endfor %}
    </div>
    <form class="search-bar" method="get">
      {% if cat %}<input type="hidden" name="cat" value="{{ cat }}">{% endif %}
      <input name="q" value="{{ q }}" placeholder="Mahsulot qidirish...">
      <button class="btn btn-steel btn-sm">Qidirish</button>
    </form>
    {% if items %}
    <div class="grid grid-3">
      {% for p in items %}
      <div class="card">
        <div class="card-img">
          {% if p.discount %}<span class="discount-badge">−{{ p.discount }}%</span>{% endif %}
          {% if p.image_data %}<img src="{{ p.image_data }}" alt="{{ p.name }}">
          {% elif p.image %}<img src="{{ url_for('media', filename=p.image) }}" alt="{{ p.name }}">
          {% else %}<span class="ph">🪟</span>{% endif %}
        </div>
        <span class="tag">{{ CATEGORIES[p.category] }}</span>
        <h3>{{ p.name }}</h3>
        <p class="desc">{{ p.description }}</p>
        <div class="price-row">
          <span class="price">
            {% if p.discount %}<s class="old-price">{{ p.price | price }}</s>{% endif %}
            {{ eff(p) | price }} <small>so'm / {{ p.unit }}</small>
          </span>
          <a class="btn btn-steel btn-sm" href="{{ url_for('product_detail', pid=p.id) }}">Batafsil</a>
        </div>
      </div>
      {% endfor %}
    </div>
    {% else %}
    <p>Bu bo'limda hozircha mahsulot yo'q.</p>
    {% endif %}
  </div>
</section>
{% endblock %}
"""

TEMPLATES['profile.html'] = r"""
{% extends "base.html" %}
{% block title %}Mening buyurtmalarim{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Salom, {{ current_user.first_name }}!</h2>
        <p style="margin-top:0.3rem">
          <span class="id-chip">Sizning ID: #{{ current_user.id }}</span>
          <small style="color:var(--alu);margin-left:0.5rem">— operatorga shu ID ni aytsangiz, sizni tez topamiz</small>
        </p>
      </div>
      <a class="btn btn-copper btn-sm" href="{{ url_for('order') }}">+ Yangi buyurtma</a>
    </div>
    {% if orders %}
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>#</th><th>Buyurtma</th><th>Rang</th><th>Miqdor</th><th>Summa</th><th>Holat</th><th>Sana</th><th></th></tr>
        </thead>
        <tbody>
          {% for o in orders %}
          <tr>
            <td>{{ o.id }}</td>
            <td><strong>{{ o.item_name }}</strong><br><small style="color:var(--alu)">{{ 'Mahsulot' if o.kind == 'mahsulot' else 'Xizmat' }}</small></td>
            <td>{{ o.color or '—' }}</td>
            <td>{{ o.quantity | price }} {{ o.unit }}</td>
            <td><strong>{{ o.total | price }}</strong> so'm</td>
            <td><span class="status {{ o.status }}">{{ STATUSES[o.status] }}</span></td>
            <td>{{ o.created_at[:16] | replace('T', ' ') }}</td>
            <td>
              {% if o.status in ('yangi', 'qabul') %}
              <form class="inline-form" method="post" action="{{ url_for('order_cancel', oid=o.id) }}"
                    onsubmit="return confirm('Buyurtma #{{ o.id }} bekor qilinsinmi?')">
                <button class="btn btn-danger btn-sm">Bekor qilish</button>
              </form>
              {% endif %}
            </td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
    <p style="margin-top:0.9rem;font-size:0.85rem;color:var(--alu)">
      💡 Buyurtma "Jarayonda" bo'lgach, bekor qilish uchun
      <a href="tel:{{ S.phone1 | replace(' ', '') }}">{{ S.phone1 }}</a> ga qo'ng'iroq qiling.
    </p>
    {% else %}
    <div class="form-card" style="text-align:center">
      <p style="margin-bottom:1rem">Hozircha buyurtmangiz yo'q.</p>
      <a class="btn btn-copper" href="{{ url_for('order') }}">Birinchi buyurtmani berish</a>
    </div>
    {% endif %}
  </div>
</section>
{% endblock %}
"""

TEMPLATES['notifications.html'] = r"""
{% extends "base.html" %}
{% block title %}Bildirishnomalar{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <div class="section-head"><h2>Bildirishnomalar</h2></div>
    {% if items %}
    <div class="notif-list">
      {% for n in items %}
      <div class="notif-item {{ '' if n.is_read else 'unread' }}">
        <div class="txt">
          <strong>{{ n.title }}</strong><br>{{ n.body }}
          <div class="time">{{ n.created_at[:16] | replace('T', ' ') }}</div>
        </div>
      </div>
      {% endfor %}
    </div>
    {% else %}
    <div class="form-card" style="text-align:center"><p>Hozircha bildirishnoma yo'q.</p></div>
    {% endif %}
  </div>
</section>
{% endblock %}
"""

TEMPLATES['services.html'] = r"""
{% extends "base.html" %}
{% block title %}Texnik xizmatlar{% endblock %}
{% block content %}
<section class="section">
  <div class="container">
    <div class="section-head">
      <h2>Texnik xizmatlar va narxlar</h2>
      <span class="sub">O'lchash · O'rnatish · Ta'mirlash</span>
    </div>
    <div class="grid grid-3">
      {% for s in items %}
      <div class="card">
        <span class="tag">Xizmat</span>
        <h3>{{ s.name }}</h3>
        <p class="desc">{{ s.description }}</p>
        <div class="price-row">
          <span class="price">{% if s.price > 0 %}{{ s.price | price }} <small>so'm / {{ s.unit }}</small>{% else %}Bepul{% endif %}</span>
          <a class="btn btn-copper btn-sm" href="{{ url_for('order', kind='xizmat', item_id=s.id) }}">Buyurtma</a>
        </div>
      </div>
      {% endfor %}
    </div>
  </div>
</section>
{% endblock %}
"""

TEMPLATES['admin/base.html'] = r"""
<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{% block title %}Admin{% endblock %} — {{ S.site_name }}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@500;600;700&family=Manrope:wght@500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{{ url_for('css') }}">
</head>
<body>
<div class="admin-layout">
  <aside class="admin-side">
    <a href="{{ url_for('admin_dashboard') }}" class="brand">
      <span class="brand-mark"></span>{{ S.site_name }}
    </a>
    <a href="{{ url_for('admin_dashboard') }}" class="{{ 'active' if request.endpoint == 'admin_dashboard' }}">📊 Bosh sahifa</a>
    <a href="{{ url_for('admin_notifications') }}" class="{{ 'active' if request.endpoint == 'admin_notifications' }}">🔔 Bildirishnomalar{% if unread_admin_count %} <span class="notif-badge" style="position:static">{{ unread_admin_count }}</span>{% endif %}</a>
    <a href="{{ url_for('admin_orders') }}" class="{{ 'active' if 'admin_order' in request.endpoint }}">📦 Buyurtmalar</a>
    <a href="{{ url_for('admin_products') }}" class="{{ 'active' if 'admin_product' in request.endpoint }}">🪟 Mahsulotlar</a>
    <a href="{{ url_for('admin_services') }}" class="{{ 'active' if 'admin_service' in request.endpoint }}">🔧 Xizmatlar</a>
    <a href="{{ url_for('admin_colors') }}" class="{{ 'active' if 'admin_color' in request.endpoint }}">🎨 Ranglar</a>
    <a href="{{ url_for('admin_finance') }}" class="{{ 'active' if 'admin_finance' in request.endpoint }}">💰 Foyda / Chiqim</a>
    <a href="{{ url_for('admin_users') }}" class="{{ 'active' if 'admin_user' in request.endpoint }}">👥 Foydalanuvchilar</a>
    <a href="{{ url_for('admin_settings') }}" class="{{ 'active' if request.endpoint == 'admin_settings' }}">⚙️ Sozlamalar</a>
    <div class="spacer"></div>
    <a href="{{ url_for('index') }}" target="_blank">🌐 Saytni ko'rish</a>
    <a href="{{ url_for('admin_logout') }}">🚪 Chiqish</a>
  </aside>
  <main class="admin-main">
    <div class="flash-wrap">
      {% with messages = get_flashed_messages(with_categories=true) %}
        {% for cat, msg in messages %}
          <div class="flash {{ cat }}">{{ msg }}</div>
        {% endfor %}
      {% endwith %}
    </div>
    {% block content %}{% endblock %}
  </main>
</div>
<script>
setTimeout(() => {
  document.querySelectorAll('.flash').forEach(f => {
    f.style.transition = 'opacity .4s'; f.style.opacity = '0';
    setTimeout(() => f.remove(), 400);
  });
}, 4000);
</script>
</body>
</html>
"""

TEMPLATES['admin/notifications.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Bildirishnomalar{% endblock %}
{% block content %}
<h1>Bildirishnomalar</h1>
{% if items %}
<div class="notif-list">
  {% for n in items %}
  <div class="notif-item {{ '' if n.is_read else 'unread' }}">
    <div class="txt">
      <strong>{{ n.title }}</strong><br>{{ n.body }}
      <div class="time">{{ n.created_at[:16] | replace('T', ' ') }}</div>
    </div>
  </div>
  {% endfor %}
</div>
{% else %}
<p>Hozircha bildirishnoma yo'q.</p>
{% endif %}
{% endblock %}
"""

TEMPLATES['admin/colors.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Ranglar{% endblock %}
{% block content %}
<h1>Ranglar (eshik, rom, deraza uchun)</h1>

<div class="grid grid-2" style="align-items:start">
  <form class="form-card" method="post" style="margin:0;max-width:none">
    <h3 style="color:var(--steel);margin-bottom:1rem">Yangi rang qo'shish</h3>
    <label for="c-name">Rang nomi</label>
    <input id="c-name" name="name" placeholder="Masalan: To'q yashil" required>
    <label for="c-hex">Rang tanlang</label>
    <input id="c-hex" name="hex" type="color" value="#0e3a57" style="height:52px;padding:4px">
    <button class="btn btn-copper">Qo'shish</button>
  </form>

  <div class="table-wrap">
    <table style="min-width:0">
      <thead><tr><th>Rang</th><th>Kod</th><th></th></tr></thead>
      <tbody>
        {% for c in items %}
        <tr>
          <td>
            <span style="display:inline-flex;align-items:center;gap:0.6rem">
              <i style="width:24px;height:24px;border-radius:50%;background:{{ c.hex }};border:1px solid rgba(0,0,0,.15);display:inline-block"></i>
              <strong>{{ c.name }}</strong>
            </span>
          </td>
          <td><code>{{ c.hex }}</code></td>
          <td>
            <form class="inline-form" method="post" action="{{ url_for('admin_color_delete', cid=c.id) }}"
                  onsubmit="return confirm('O\'chirilsinmi?')">
              <button class="btn btn-danger btn-sm">×</button>
            </form>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</div>
{% endblock %}
"""

TEMPLATES['admin/dashboard.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Bosh sahifa{% endblock %}
{% block content %}
<h1>Boshqaruv paneli</h1>

<div class="stat-grid">
  <div class="stat"><div class="label">Buyurtmalar (jami)</div><div class="value">{{ stats.orders_total }}</div></div>
  <div class="stat"><div class="label">Yangi buyurtmalar</div><div class="value" style="color:var(--copper)">{{ stats.orders_new }}</div></div>
  <div class="stat"><div class="label">Foydalanuvchilar</div><div class="value">{{ stats.users }}</div></div>
  <div class="stat"><div class="label">Mahsulot / Xizmat</div><div class="value">{{ stats.products }} / {{ stats.services }}</div></div>
  <div class="stat kirim"><div class="label">Foyda</div><div class="value">{{ stats.kirim | price }}</div></div>
  <div class="stat chiqim"><div class="label">Chiqim</div><div class="value">{{ stats.chiqim | price }}</div></div>
  <div class="stat balans"><div class="label">Sof foyda (so'm)</div><div class="value">{{ stats.balans | price }}</div></div>
</div>

<div class="section-head">
  <h2 style="font-size:1.15rem;color:var(--steel)">So'nggi buyurtmalar</h2>
  <a class="btn btn-ghost btn-sm" href="{{ url_for('admin_orders') }}">Hammasi</a>
</div>
<div class="table-wrap">
  <table>
    <thead><tr><th>#</th><th>Mijoz</th><th>Buyurtma</th><th>Summa</th><th>Holat</th><th>Sana</th></tr></thead>
    <tbody>
      {% for o in recent %}
      <tr>
        <td>{{ o.id }}</td>
        <td><strong>{{ o.first_name }} {{ o.last_name or '' }}</strong><br><small>{{ o.phone }}</small></td>
        <td>{{ o.item_name }}{% if o.color %} <small>({{ o.color }})</small>{% endif %}</td>
        <td>{{ o.total | price }} so'm</td>
        <td><span class="status {{ o.status }}">{{ STATUSES[o.status] }}</span></td>
        <td>{{ o.created_at[:16] | replace('T', ' ') }}</td>
      </tr>
      {% else %}
      <tr><td colspan="6">Hozircha buyurtma yo'q.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
"""

TEMPLATES['admin/finance.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Kirim / Chiqim{% endblock %}
{% block content %}
<h1>Moliya — foyda va chiqimlar</h1>

<div class="stat-grid" style="grid-template-columns:repeat(3,1fr)">
  <div class="stat kirim"><div class="label">Jami foyda</div><div class="value">{{ kirim | price }}</div></div>
  <div class="stat chiqim"><div class="label">Jami chiqim</div><div class="value">{{ chiqim | price }}</div></div>
  <div class="stat balans"><div class="label">Sof foyda (so'm)</div><div class="value">{{ balans | price }}</div></div>
</div>

<div class="grid grid-2" style="align-items:start">
  <form class="form-card" method="post" style="margin:0;max-width:none">
    <h3 style="color:var(--steel);margin-bottom:1rem">Yozuv qo'shish</h3>
    <label for="t-type">Turi</label>
    <select id="t-type" name="ttype">
      <option value="kirim">Foyda (+)</option>
      <option value="chiqim">Chiqim (−)</option>
    </select>
    <label for="t-amount">Summa (so'm)</label>
    <input id="t-amount" name="amount" type="number" step="1000" min="1" required>
    <label for="t-desc">Izoh</label>
    <input id="t-desc" name="description" placeholder="Masalan: profil xarid qilindi">
    <button class="btn btn-copper">Qo'shish</button>
  </form>

  <div class="table-wrap">
    <table style="min-width:0">
      <thead><tr><th>Turi</th><th>Summa</th><th>Izoh</th><th>Sana</th><th></th></tr></thead>
      <tbody>
        {% for t in items %}
        <tr>
          <td><span class="status {{ 'yetkazildi' if t.ttype == 'kirim' else 'bekor' }}">{{ 'Foyda' if t.ttype == 'kirim' else 'Chiqim' }}</span></td>
          <td><strong>{{ '+' if t.ttype == 'kirim' else '−' }}{{ t.amount | price }}</strong></td>
          <td><small>{{ t.description or '—' }}</small></td>
          <td><small>{{ t.created_at[:16] | replace('T', ' ') }}</small></td>
          <td>
            <form class="inline-form" method="post" action="{{ url_for('admin_finance_delete', tid=t.id) }}"
                  onsubmit="return confirm('O\'chirilsinmi?')">
              <button class="btn btn-danger btn-sm">×</button>
            </form>
          </td>
        </tr>
        {% else %}
        <tr><td colspan="5">Hozircha yozuv yo'q.</td></tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</div>
{% endblock %}
"""

TEMPLATES['admin/login.html'] = r"""
<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Admin kirish — {{ S.site_name }}</title>
  <link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@600;700&family=Manrope:wght@500;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{{ url_for('css') }}">
</head>
<body style="display:grid;place-items:center;min-height:100vh;background:linear-gradient(160deg,var(--steel),#071f31)">
  <form class="form-card" method="post" style="width:min(400px,92%)">
    <div class="brand" style="justify-content:center;margin-bottom:1.4rem">
      <span class="brand-mark"></span>{{ S.site_name }} · Admin
    </div>
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% for cat, msg in messages %}
        <div class="flash {{ cat }}" style="position:static;margin-bottom:1rem;max-width:none">{{ msg }}</div>
      {% endfor %}
    {% endwith %}
    <label for="email">Email</label>
    <input id="email" name="email" type="email" required autocomplete="username">
    <label for="password">Parol</label>
    <input id="password" name="password" type="password" required autocomplete="current-password">
    <button class="btn btn-steel" style="width:100%;justify-content:center">Kirish</button>
  </form>
</body>
</html>
"""

TEMPLATES['admin/orders.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Buyurtmalar{% endblock %}
{% block content %}
<h1>Buyurtmalar</h1>

<form class="search-bar" method="get">
  {% if st %}<input type="hidden" name="status" value="{{ st }}">{% endif %}
  <input name="q" value="{{ q }}" placeholder="Qidirish: ID, telefon, ism, familiya, mahsulot...">
  <button class="btn btn-steel btn-sm">Qidirish</button>
</form>

<div class="filter-row">
  <a href="{{ url_for('admin_orders') }}" class="{{ 'active' if not st }}">Hammasi</a>
  {% for key, name in STATUSES.items() %}
    <a href="{{ url_for('admin_orders', status=key) }}" class="{{ 'active' if st == key }}">{{ name }}</a>
  {% endfor %}
</div>

<div class="table-wrap">
  <table>
    <thead>
      <tr><th>#</th><th>Mijoz</th><th>Buyurtma</th><th>Rang</th><th>Miqdor</th><th>Summa</th><th>Manzil / Izoh</th><th>Holat</th><th>Sana</th></tr>
    </thead>
    <tbody>
      {% for o in orders %}
      <tr>
        <td>{{ o.id }}</td>
        <td>
          <a href="{{ url_for('admin_user_detail', uid=o.user_id) }}"><strong>{{ o.first_name }} {{ o.last_name or '' }}</strong></a><br>
          <a href="tel:{{ o.phone }}"><small>{{ o.phone }}</small></a>
        </td>
        <td>{{ o.item_name }}<br><small style="color:var(--alu)">{{ 'Mahsulot' if o.kind == 'mahsulot' else 'Xizmat' }}</small></td>
        <td>{{ o.color or '—' }}</td>
        <td>{{ o.quantity | price }} {{ o.unit }}</td>
        <td><strong>{{ o.total | price }}</strong></td>
        <td style="max-width:200px"><small>{{ o.address or '—' }}{% if o.note %}<br>💬 {{ o.note }}{% endif %}</small></td>
        <td>
          <form class="inline-form" method="post" action="{{ url_for('admin_order_status', oid=o.id) }}">
            <select name="status" class="mini-select" onchange="this.form.submit()">
              {% for key, name in STATUSES.items() %}
              <option value="{{ key }}" {{ 'selected' if o.status == key }}>{{ name }}</option>
              {% endfor %}
            </select>
          </form>
        </td>
        <td><small>{{ o.created_at[:16] | replace('T', ' ') }}</small></td>
      </tr>
      {% else %}
      <tr><td colspan="9">Buyurtma topilmadi.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
<p style="margin-top:1rem;font-size:0.85rem;color:var(--alu)">
  💡 Holat "Yetkazildi" qilinsa, buyurtma summasi avtomatik <strong>foyda</strong>ga yoziladi.
</p>
{% endblock %}
"""

TEMPLATES['admin/product_form.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}{{ 'Tahrirlash' if p else 'Yangi mahsulot' }}{% endblock %}
{% block content %}
<h1>{{ p.name if p else 'Yangi mahsulot' }}</h1>

<form class="form-card form-wide" method="post" enctype="multipart/form-data" style="margin:0">
  <label for="name">Nomi</label>
  <input id="name" name="name" required value="{{ p.name if p else '' }}">

  <div class="form-row">
    <div>
      <label for="category">Kategoriya</label>
      <select id="category" name="category">
        {% for key, name in CATEGORIES.items() %}
        <option value="{{ key }}" {{ 'selected' if p and p.category == key }}>{{ name }}</option>
        {% endfor %}
      </select>
    </div>
    <div>
      <label for="unit">Birlik</label>
      <select id="unit" name="unit">
        {% for u in ['dona', 'm2', 'metr', 'komplekt'] %}
        <option value="{{ u }}" {{ 'selected' if p and p.unit == u }}>{{ u }}</option>
        {% endfor %}
      </select>
    </div>
  </div>

  <div class="form-row">
    <div>
      <label for="price">Narx (so'm)</label>
      <input id="price" name="price" type="number" step="1000" min="0" required
             value="{{ p.price | int if p else '' }}">
    </div>
    <div>
      <label for="discount">Chegirma % <span class="opt">(0 = chegirmasiz, maks. 90)</span></label>
      <input id="discount" name="discount" type="number" min="0" max="90" step="5"
             value="{{ p.discount if p else 0 }}">
    </div>
  </div>

  <label for="description">Tavsif</label>
  <textarea id="description" name="description">{{ p.description if p else '' }}</textarea>

  <label for="image">Rasm <span class="opt">(maks. 15 MB{% if p and (p.image_data or p.image) %} — yangi tanlansa, eskisini almashtiradi{% endif %})</span></label>
  <input id="image" name="image" type="file" accept="image/*">
  {% if p and (p.image_data or p.image) %}
  <div class="card-img" style="height:120px;max-width:200px;margin-bottom:1rem">
    {% if p.image_data %}<img src="{{ p.image_data }}" alt="joriy rasm">
    {% else %}<img src="{{ url_for('media', filename=p.image) }}" alt="joriy rasm">{% endif %}
  </div>
  {% endif %}

  <div class="checkbox-row">
    <input type="checkbox" id="active" name="active" {{ 'checked' if not p or p.active }}>
    <label for="active" style="margin:0">Saytda ko'rsatilsin</label>
  </div>

  <button class="btn btn-copper">Saqlash</button>
  <a class="btn btn-ghost" href="{{ url_for('admin_products') }}">Bekor qilish</a>
</form>
{% endblock %}
"""

TEMPLATES['admin/products.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Mahsulotlar{% endblock %}
{% block content %}
<div class="section-head">
  <h1 style="margin:0">Mahsulotlar</h1>
  <a class="btn btn-copper btn-sm" href="{{ url_for('admin_product_form') }}">+ Yangi mahsulot</a>
</div>

<div class="table-wrap">
  <table>
    <thead><tr><th>#</th><th>Rasm</th><th>Nomi</th><th>Kategoriya</th><th>Narx</th><th>Chegirma</th><th>Faol</th><th></th></tr></thead>
    <tbody>
      {% for p in items %}
      <tr>
        <td>{{ p.id }}</td>
        <td>
          {% if p.image_data %}<img src="{{ p.image_data }}" style="width:52px;height:40px;object-fit:cover;border-radius:6px">
          {% elif p.image %}<img src="{{ url_for('media', filename=p.image) }}" style="width:52px;height:40px;object-fit:cover;border-radius:6px">
          {% else %}🪟{% endif %}
        </td>
        <td><strong>{{ p.name }}</strong></td>
        <td>{{ CATEGORIES[p.category] }}</td>
        <td>
          {% if p.discount %}<s class="old-price">{{ p.price | price }}</s> {{ eff(p) | price }}{% else %}{{ p.price | price }}{% endif %}
          so'm / {{ p.unit }}
        </td>
        <td>{% if p.discount %}<span class="discount-badge" style="position:static">−{{ p.discount }}%</span>{% else %}—{% endif %}</td>
        <td>{{ '✅' if p.active else '⛔' }}</td>
        <td style="white-space:nowrap">
          <a class="btn btn-ghost btn-sm" href="{{ url_for('admin_product_form', pid=p.id) }}">Tahrirlash</a>
          <form class="inline-form" method="post" action="{{ url_for('admin_product_delete', pid=p.id) }}"
                onsubmit="return confirm('O\'chirilsinmi?')">
            <button class="btn btn-danger btn-sm">O'chirish</button>
          </form>
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
"""

TEMPLATES['admin/services.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Xizmatlar{% endblock %}
{% block content %}
<h1>Texnik xizmatlar</h1>

<div class="grid grid-2" style="align-items:start">
  <div>
    <form class="form-card" method="post" style="margin:0;max-width:none">
      <h3 style="color:var(--steel);margin-bottom:1rem" id="form-title">Yangi xizmat qo'shish</h3>
      <input type="hidden" name="sid" id="f-sid">
      <label for="f-name">Nomi</label>
      <input id="f-name" name="name" required>
      <label for="f-desc">Tavsif</label>
      <textarea id="f-desc" name="description"></textarea>
      <div class="form-row">
        <div>
          <label for="f-price">Narx (so'm, 0 = bepul)</label>
          <input id="f-price" name="price" type="number" step="1000" min="0" value="0">
        </div>
        <div>
          <label for="f-unit">Birlik</label>
          <select id="f-unit" name="unit">
            {% for u in ['xizmat', 'dona', 'm2', 'soat'] %}
            <option value="{{ u }}">{{ u }}</option>
            {% endfor %}
          </select>
        </div>
      </div>
      <div class="checkbox-row">
        <input type="checkbox" id="f-active" name="active" checked>
        <label for="f-active" style="margin:0">Saytda ko'rsatilsin</label>
      </div>
      <button class="btn btn-copper">Saqlash</button>
      <button type="button" class="btn btn-ghost" onclick="resetForm()">Tozalash</button>
    </form>
  </div>

  <div class="table-wrap">
    <table style="min-width:0">
      <thead><tr><th>Xizmat</th><th>Narx</th><th>Faol</th><th></th></tr></thead>
      <tbody>
        {% for s in items %}
        <tr>
          <td><strong>{{ s.name }}</strong><br><small style="color:var(--alu)">{{ s.description or '' }}</small></td>
          <td>{% if s.price > 0 %}{{ s.price | price }} / {{ s.unit }}{% else %}Bepul{% endif %}</td>
          <td>{{ '✅' if s.active else '⛔' }}</td>
          <td style="white-space:nowrap">
            <button class="btn btn-ghost btn-sm"
                    onclick='editService({{ s.id }}, {{ s.name | tojson }}, {{ (s.description or "") | tojson }}, {{ s.price }}, {{ s.unit | tojson }}, {{ s.active }})'>
              Tahrirlash
            </button>
            <form class="inline-form" method="post" action="{{ url_for('admin_service_delete', sid=s.id) }}"
                  onsubmit="return confirm('O\'chirilsinmi?')">
              <button class="btn btn-danger btn-sm">×</button>
            </form>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</div>

<script>
function editService(id, name, desc, price, unit, active) {
  document.getElementById('f-sid').value = id;
  document.getElementById('f-name').value = name;
  document.getElementById('f-desc').value = desc;
  document.getElementById('f-price').value = price;
  document.getElementById('f-unit').value = unit;
  document.getElementById('f-active').checked = !!active;
  document.getElementById('form-title').textContent = 'Xizmatni tahrirlash: ' + name;
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
function resetForm() {
  document.getElementById('f-sid').value = '';
  document.getElementById('f-name').value = '';
  document.getElementById('f-desc').value = '';
  document.getElementById('f-price').value = 0;
  document.getElementById('f-active').checked = true;
  document.getElementById('form-title').textContent = "Yangi xizmat qo'shish";
}
</script>
{% endblock %}
"""

TEMPLATES['admin/settings.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Sozlamalar{% endblock %}
{% block content %}
<h1>Sozlamalar</h1>

<div class="grid grid-2" style="align-items:start">
  <form class="form-card" method="post" style="margin:0;max-width:none">
    <input type="hidden" name="form" value="site">
    <h3 style="color:var(--steel);margin-bottom:1rem">Sayt sozlamalari</h3>

    <label for="site_name">Sayt nomi</label>
    <input id="site_name" name="site_name" value="{{ S.site_name }}" required>

    <label for="tagline">Shior (bosh sahifadagi katta matn)</label>
    <input id="tagline" name="tagline" value="{{ S.tagline }}">

    <label for="about">Sayt haqida qisqa matn</label>
    <textarea id="about" name="about">{{ S.about }}</textarea>

    <div class="form-row">
      <div>
        <label for="phone1">Telefon 1</label>
        <input id="phone1" name="phone1" value="{{ S.phone1 }}">
      </div>
      <div>
        <label for="phone2">Telefon 2</label>
        <input id="phone2" name="phone2" value="{{ S.phone2 }}">
      </div>
    </div>

    <div class="form-row">
      <div>
        <label for="telegram1">Telegram akkaunt 1 (havola)</label>
        <input id="telegram1" name="telegram1" value="{{ S.telegram1 }}">
      </div>
      <div>
        <label for="telegram2">Telegram akkaunt 2 (havola)</label>
        <input id="telegram2" name="telegram2" value="{{ S.telegram2 }}">
      </div>
    </div>

    <div class="form-row">
      <div>
        <label for="telegram_channel">Telegram kanal (havola)</label>
        <input id="telegram_channel" name="telegram_channel" value="{{ S.telegram_channel }}">
      </div>
      <div>
        <label for="instagram">Instagram (havola)</label>
        <input id="instagram" name="instagram" value="{{ S.instagram }}">
      </div>
    </div>

    <label for="address">Manzil (do'kon / ofis)</label>
    <input id="address" name="address" value="{{ S.address }}">

    <label for="work_hours">Ish vaqti</label>
    <input id="work_hours" name="work_hours" value="{{ S.work_hours }}">

    <label for="delivery_info">Yetkazib berish shartlari</label>
    <textarea id="delivery_info" name="delivery_info">{{ S.delivery_info }}</textarea>

    <button class="btn btn-copper">Saqlash</button>
  </form>

  <form class="form-card" method="post" style="margin:0;max-width:none">
    <input type="hidden" name="form" value="admin">
    <h3 style="color:var(--steel);margin-bottom:1rem">Admin hisobi</h3>

    <label for="email">Admin email</label>
    <input id="email" name="email" type="email" value="{{ admin.email }}" autocomplete="username">

    <label for="password">Yangi parol <span class="opt">(o'zgartirmasangiz — bo'sh qoldiring)</span></label>
    <input id="password" name="password" type="password" autocomplete="new-password" minlength="6">

    <label for="password2">Yangi parolni takrorlang</label>
    <input id="password2" name="password2" type="password" autocomplete="new-password">

    <button class="btn btn-steel">Yangilash</button>
    <p style="font-size:0.85rem;color:var(--alu);margin-top:0.8rem">
      ⚠️ Standart parol <code>admin123</code> bo'lsa, albatta o'zgartiring!
    </p>
  </form>
</div>
{% endblock %}
"""

TEMPLATES['admin/user_detail.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}{{ u.first_name }}{% endblock %}
{% block content %}
<h1>{{ u.first_name }} {{ u.last_name or '' }} <span class="id-chip" style="font-size:0.9rem;vertical-align:middle">ID #{{ u.id }}</span></h1>
<p style="margin-bottom:1.6rem">
  📞 <a href="tel:{{ u.phone }}"><strong>{{ u.phone }}</strong></a> ·
  Ro'yxatdan o'tgan: {{ u.created_at[:16] | replace('T', ' ') }}
</p>

<h2 style="font-size:1.1rem;color:var(--steel);margin-bottom:1rem">Buyurtmalari — kim nimani olgan</h2>
<div class="table-wrap">
  <table>
    <thead><tr><th>#</th><th>Buyurtma</th><th>Rang</th><th>Miqdor</th><th>Summa</th><th>Manzil / Izoh</th><th>Holat</th><th>Sana</th></tr></thead>
    <tbody>
      {% for o in orders %}
      <tr>
        <td>{{ o.id }}</td>
        <td><strong>{{ o.item_name }}</strong><br><small style="color:var(--alu)">{{ 'Mahsulot' if o.kind == 'mahsulot' else 'Xizmat' }}</small></td>
        <td>{{ o.color or '—' }}</td>
        <td>{{ o.quantity | price }} {{ o.unit }}</td>
        <td><strong>{{ o.total | price }}</strong> so'm</td>
        <td style="max-width:220px"><small>{{ o.address or '—' }}{% if o.note %}<br>💬 {{ o.note }}{% endif %}</small></td>
        <td><span class="status {{ o.status }}">{{ STATUSES[o.status] }}</span></td>
        <td><small>{{ o.created_at[:16] | replace('T', ' ') }}</small></td>
      </tr>
      {% else %}
      <tr><td colspan="8">Buyurtma yo'q.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
<p style="margin-top:1.2rem"><a class="btn btn-ghost btn-sm" href="{{ url_for('admin_users') }}">← Ortga</a></p>
{% endblock %}
"""

TEMPLATES['admin/users.html'] = r"""
{% extends "admin/base.html" %}
{% block title %}Foydalanuvchilar{% endblock %}
{% block content %}
<h1>Foydalanuvchilar</h1>
<form class="search-bar" method="get">
  <input name="q" value="{{ q }}" placeholder="Qidirish: ID (masalan 7), telefon, ism yoki familiya...">
  <button class="btn btn-steel btn-sm">Qidirish</button>
  {% if q %}<a class="btn btn-ghost btn-sm" href="{{ url_for('admin_users') }}">Tozalash</a>{% endif %}
</form>
<div class="table-wrap">
  <table>
    <thead><tr><th>ID</th><th>Ism-familiya</th><th>Telefon</th><th>Buyurtmalar</th><th>Xarid summasi</th><th>Ro'yxatdan o'tgan</th><th></th></tr></thead>
    <tbody>
      {% for u in users %}
      <tr>
        <td><span class="id-chip">#{{ u.id }}</span></td>
        <td><strong>{{ u.first_name }} {{ u.last_name or '' }}</strong></td>
        <td><a href="tel:{{ u.phone }}">{{ u.phone }}</a></td>
        <td>{{ u.ocount }} ta</td>
        <td>{{ u.spent | price }} so'm</td>
        <td><small>{{ u.created_at[:16] | replace('T', ' ') }}</small></td>
        <td><a class="btn btn-ghost btn-sm" href="{{ url_for('admin_user_detail', uid=u.id) }}">Ko'rish</a></td>
      </tr>
      {% else %}
      <tr><td colspan="7">{% if q %}"{{ q }}" bo'yicha hech kim topilmadi.{% else %}Hozircha foydalanuvchi yo'q.{% endif %}</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
"""


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024  # 15 MB (telefon kamera rasmlari uchun)


app.jinja_loader = jinja2.DictLoader(TEMPLATES)


@app.route("/style.css")
def css():
    return Response(CSS, mimetype="text/css")
app.permanent_session_lifetime = timedelta(days=30)  # sessiya 30 kun saqlanadi


# ─────────────────────────── DB ───────────────────────────

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone TEXT UNIQUE NOT NULL,
        first_name TEXT NOT NULL,
        last_name TEXT,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS colors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        hex TEXT NOT NULL DEFAULT '#ffffff'
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,           -- rom | eshik | deraza
        description TEXT,
        price REAL NOT NULL DEFAULT 0,
        unit TEXT NOT NULL DEFAULT 'dona',-- dona | m2 | metr
        image TEXT,
        discount INTEGER NOT NULL DEFAULT 0,  -- chegirma foizda (0-90)
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL DEFAULT 0,
        unit TEXT NOT NULL DEFAULT 'xizmat',
        active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        kind TEXT NOT NULL,               -- mahsulot | xizmat
        item_id INTEGER,
        item_name TEXT NOT NULL,
        color TEXT,
        quantity REAL NOT NULL DEFAULT 1,
        unit TEXT,
        unit_price REAL NOT NULL DEFAULT 0,
        total REAL NOT NULL DEFAULT 0,
        address TEXT,
        note TEXT,
        status TEXT NOT NULL DEFAULT 'yangi', -- yangi|qabul|jarayonda|yetkazildi|bekor
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ttype TEXT NOT NULL,              -- kirim | chiqim
        amount REAL NOT NULL,
        description TEXT,
        order_id INTEGER,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        audience TEXT NOT NULL,           -- admin | user
        user_id INTEGER,                  -- audience='user' bo'lsa to'ldiriladi
        title TEXT NOT NULL,
        body TEXT,
        is_read INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    );
    """)
    # Migratsiya: eski bazada ba'zi ustunlar bo'lmasa — qo'shamiz
    cols = [r[1] for r in db.execute("PRAGMA table_info(products)")]
    if "discount" not in cols:
        db.execute("ALTER TABLE products ADD COLUMN discount INTEGER NOT NULL DEFAULT 0")
    if "image_data" not in cols:
        # Rasmlarni endi to'g'ridan-to'g'ri bazada (base64) saqlaymiz — bu Railway'da
        # fayl tizimi tiklanganda ham rasmlar yo'qolib qolmasligini ta'minlaydi
        db.execute("ALTER TABLE products ADD COLUMN image_data TEXT")

    # Boshlang'ich sozlamalar
    defaults = {
        "site_name": "AKFA ROM",
        "tagline": "Eshik, deraza va alyumin romlar — o'lchab, yasab, o'rnatib beramiz",
        "phone1": "+998 90 000 00 00",
        "phone2": "+998 91 000 00 00",
        "telegram1": "https://t.me/akfa_admin1",
        "telegram2": "https://t.me/akfa_admin2",
        "telegram_channel": "https://t.me/akfa_kanal",
        "instagram": "https://instagram.com/akfa_rom",
        "address": "Toshkent sh., Chilonzor tumani, Bunyodkor ko'chasi, 12-uy",
        "work_hours": "Dush–Shan: 9:00 – 19:00, Yakshanba: dam olish",
        "delivery_info": ("Toshkent shahri bo'ylab yetkazib berish — bepul. "
                          "Viloyatlarga yetkazib berish masofaga qarab kelishiladi. "
                          "O'rnatish xizmati alohida buyurtma qilinadi."),
        "about": ("AKFA profillaridan sifatli eshik, deraza va romlar tayyorlaymiz. "
                  "5 yildan ortiq tajriba, kafolat va bepul o'lchash xizmati."),
    }
    for k, v in defaults.items():
        db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))

    # Standart admin (birinchi ishga tushirishda)
    cur = db.execute("SELECT COUNT(*) c FROM admin")
    if cur.fetchone()[0] == 0:
        db.execute("INSERT INTO admin(email,password_hash) VALUES(?,?)",
                   ("admin@akfa.com", generate_password_hash("admin123")))
    else:
        # Eski standart emailni yangisiga o'tkazish
        db.execute("UPDATE admin SET email='admin@akfa.com' WHERE email='admin@akfa.uz'")

    # Boshlang'ich ranglar
    cur = db.execute("SELECT COUNT(*) c FROM colors")
    if cur.fetchone()[0] == 0:
        for name, hx in [("Oq", "#f5f5f5"), ("Qora", "#1c1c1c"),
                         ("Jigarrang", "#6b4226"), ("Kulrang", "#8d949a"),
                         ("Yog'och (laminat)", "#a9743f")]:
            db.execute("INSERT INTO colors(name,hex) VALUES(?,?)", (name, hx))

    # Namuna mahsulot va xizmatlar (bo'sh bo'lsa)
    cur = db.execute("SELECT COUNT(*) c FROM products")
    if cur.fetchone()[0] == 0:
        now = datetime.now().isoformat(timespec="seconds")
        samples = [
            ("AKFA alyumin rom (sovuq profil)", "rom",
             "Balkon va ayvonlar uchun yengil alyumin rom. Har qanday o'lchamda.", 450000, "m2"),
            ("AKFA issiq alyumin rom", "rom",
             "Termoko'prikli issiq profil — qishda issiq, yozda salqin.", 780000, "m2"),
            ("AKFA kirish eshigi", "eshik",
             "Mustahkam alyumin kirish eshigi, qulf va furnitura bilan.", 2500000, "dona"),
            ("AKFA ichki eshik", "eshik",
             "Ofis va uy uchun oynali/oynasiz ichki eshiklar.", 1600000, "dona"),
            ("AKFA deraza (2 tavaqali)", "deraza",
             "Ikki tavaqali deraza, moskit to'ri bilan.", 950000, "m2"),
            ("AKFA slayder deraza", "deraza",
             "Surma (slayder) tizimli deraza — joy tejaydi.", 1100000, "m2"),
        ]
        for n, c, d, p, u in samples:
            db.execute("""INSERT INTO products(name,category,description,price,unit,created_at)
                          VALUES(?,?,?,?,?,?)""", (n, c, d, p, u, now))
        # Namuna chegirmalar
        db.execute("UPDATE products SET discount=15 WHERE id=5")
        db.execute("UPDATE products SET discount=10 WHERE id=2")

    cur = db.execute("SELECT COUNT(*) c FROM services")
    if cur.fetchone()[0] == 0:
        for n, d, p, u in [
            ("Bepul o'lchash", "Ustamiz manzilingizga borib, aniq o'lchab beradi.", 0, "xizmat"),
            ("O'rnatish (montaj)", "Deraza va eshiklarni professional o'rnatish.", 150000, "dona"),
            ("Moskit to'ri", "Har qanday o'lchamdagi derazaga moskit to'ri.", 120000, "dona"),
            ("Ta'mirlash / sozlash", "Furnitura almashtirish, tavaqa sozlash, plomba almashtirish.", 100000, "xizmat"),
        ]:
            db.execute("INSERT INTO services(name,description,price,unit) VALUES(?,?,?,?)",
                       (n, d, p, u))

    db.commit()
    db.close()


def get_or_create_secret_key():
    """SECRET_KEY doim bir xil qolishi kerak — aks holda har qayta ishga
    tushganda (Railway redeploy) barcha foydalanuvchi sessiyalari (kirishlari)
    bekor bo'lib qoladi. Avval muhit o'zgaruvchisiga, bo'lmasa bazada
    saqlangan qiymatga qaraymiz; ikkalasi ham bo'lmasa — yaratib, bazaga
    yozib qo'yamiz (shu bilan keyingi ishga tushirishlarda ham bir xil qoladi).
    """
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    dbc = sqlite3.connect(DB_PATH)
    dbc.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    row = dbc.execute("SELECT value FROM settings WHERE key='_secret_key'").fetchone()
    if row and row[0]:
        key = row[0]
    else:
        key = secrets.token_hex(32)
        dbc.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('_secret_key',?)", (key,))
        dbc.commit()
    dbc.close()
    return key


# ─────────────────────── Yordamchilar ───────────────────────

CATEGORIES = {"rom": "Romlar", "eshik": "Eshiklar", "deraza": "Derazalar"}
STATUSES = {"yangi": "Yangi", "qabul": "Qabul qilindi", "jarayonda": "Jarayonda",
            "yetkazildi": "Yetkazildi", "bekor": "Bekor qilindi"}


def get_settings():
    db = get_db()
    return {r["key"]: r["value"] for r in db.execute("SELECT key,value FROM settings")
            if not r["key"].startswith("_")}


def set_setting(key, value):
    get_db().execute(
        "INSERT INTO settings(key,value) VALUES(?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def normalize_phone(raw):
    """Raqamni doimiy, bir xil shaklga keltiradi: +998XXXXXXXXX.
    Foydalanuvchi "+998 90 123 45 67", "998901234567", "90 123 45 67",
    "8-998-90-123-45-67" — qanday yozmasin, natija bir xil bo'ladi, shu
    sababli bir xil raqamdan har doim bitta akkauntga kirib, eski
    buyurtmalar saqlanib qoladi.
    """
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) < 9:
        return None
    last9 = digits[-9:]
    if last9[0] == "0":
        return None
    return "+998" + last9


def fmt_price(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "0"
    if v == int(v):
        v = int(v)
    return f"{v:,}".replace(",", " ")


app.jinja_env.filters["price"] = fmt_price


def eff_price(row):
    """Chegirma hisobga olingan narx."""
    try:
        d = row["discount"] or 0
    except (KeyError, IndexError):
        d = 0
    return round(row["price"] * (100 - d) / 100)


app.jinja_env.globals["eff"] = eff_price


def notify_admin(title, body=""):
    get_db().execute(
        "INSERT INTO notifications(audience,user_id,title,body,created_at) "
        "VALUES('admin',NULL,?,?,?)",
        (title, body, datetime.now().isoformat(timespec="seconds")))


def notify_user(user_id, title, body=""):
    get_db().execute(
        "INSERT INTO notifications(audience,user_id,title,body,created_at) "
        "VALUES('user',?,?,?,?)",
        (user_id, title, body, datetime.now().isoformat(timespec="seconds")))


@app.context_processor
def inject_globals():
    ctx = {"S": get_settings(), "CATEGORIES": CATEGORIES, "STATUSES": STATUSES}
    uid = session.get("user_id")
    ctx["current_user"] = None
    ctx["unread_user_count"] = 0
    ctx["unread_admin_count"] = 0
    if uid:
        ctx["current_user"] = get_db().execute(
            "SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if ctx["current_user"]:
            ctx["unread_user_count"] = get_db().execute(
                "SELECT COUNT(*) c FROM notifications WHERE audience='user' "
                "AND user_id=? AND is_read=0", (uid,)).fetchone()["c"]
    if session.get("admin_id"):
        ctx["unread_admin_count"] = get_db().execute(
            "SELECT COUNT(*) c FROM notifications WHERE audience='admin' "
            "AND is_read=0").fetchone()["c"]
    return ctx


def login_required(f):
    @wraps(f)
    def w(*a, **kw):
        if not session.get("user_id"):
            flash("Buyurtma berish uchun avval kiring", "warn")
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return w


def admin_required(f):
    @wraps(f)
    def w(*a, **kw):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login"))
        return f(*a, **kw)
    return w


def save_image_b64(file):
    """Yuklangan rasmni to'g'ridan-to'g'ri bazaga (base64 ko'rinishida) saqlaydi.
    Bu Railway kabi platformalarda konteyner fayl tizimi tiklanganda ham
    (Volume ulanmagan bo'lsa ham) rasmlar yo'qolib qolmasligini ta'minlaydi,
    chunki rasm endi diskdagi faylda emas, ma'lumotlar bazasida saqlanadi.
    """
    if not file or not file.filename:
        return None
    fname = file.filename
    ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
    if ext not in ALLOWED_EXT:
        return None
    raw = file.read()
    if not raw:
        return None
    mime = "jpeg" if ext == "jpg" else ext
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/{mime};base64,{b64}"


from flask import send_from_directory


@app.route("/media/<path:filename>")
def media(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.errorhandler(413)
def too_large(e):
    flash("Fayl juda katta (maksimal 15 MB). Rasmni biroz siqib qayta yuklab ko'ring.", "error")
    return redirect(request.referrer or url_for("index"))


@app.route("/robots.txt")
def robots_txt():
    body = "User-agent: *\nAllow: /\nSitemap: " + url_for('sitemap_xml', _external=True)
    return Response(body, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap_xml():
    db = get_db()
    urls = [
        url_for('index', _external=True),
        url_for('products_page', _external=True),
        url_for('services_page', _external=True),
        url_for('delivery_page', _external=True),
    ]
    for p in db.execute("SELECT id FROM products WHERE active=1"):
        urls.append(url_for('product_detail', pid=p['id'], _external=True))
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        xml.append(f"<url><loc>{u}</loc></url>")
    xml.append("</urlset>")
    return Response("\n".join(xml), mimetype="application/xml")


# ─────────────────────── Ommaviy sahifalar ───────────────────────

@app.route("/")
def index():
    db = get_db()
    products = db.execute(
        "SELECT * FROM products WHERE active=1 ORDER BY id DESC LIMIT 6").fetchall()
    services = db.execute(
        "SELECT * FROM services WHERE active=1 ORDER BY id LIMIT 6").fetchall()
    counts = {c: db.execute(
        "SELECT COUNT(*) c FROM products WHERE active=1 AND category=?", (c,)
    ).fetchone()["c"] for c in CATEGORIES}
    return render_template("index.html", products=products, services=services,
                           counts=counts)


@app.route("/mahsulotlar")
def products_page():
    cat = request.args.get("cat", "")
    q = (request.args.get("q") or "").strip()
    db = get_db()
    sql = "SELECT * FROM products WHERE active=1"
    args = []
    if cat in CATEGORIES:
        sql += " AND category=?"
        args.append(cat)
    else:
        cat = ""
    if q:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]
    items = db.execute(sql + " ORDER BY discount DESC, id DESC", args).fetchall()
    return render_template("products.html", items=items, cat=cat, q=q)


@app.route("/mahsulot/<int:pid>")
def product_detail(pid):
    db = get_db()
    p = db.execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone()
    if not p:
        abort(404)
    colors = db.execute("SELECT * FROM colors ORDER BY id").fetchall()
    return render_template("product_detail.html", p=p, colors=colors)


@app.route("/xizmatlar")
def services_page():
    items = get_db().execute(
        "SELECT * FROM services WHERE active=1 ORDER BY id").fetchall()
    return render_template("services.html", items=items)


@app.route("/yetkazib-berish")
def delivery_page():
    return render_template("delivery.html")


# ─────────────────────── Foydalanuvchi ───────────────────────

@app.route("/kirish", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = normalize_phone(request.form.get("phone"))
        first = (request.form.get("first_name") or "").strip()
        last = (request.form.get("last_name") or "").strip() or None
        if not phone:
            flash("Telefon raqam noto'g'ri. Masalan: +998 90 123 45 67", "error")
            return render_template("login.html")
        if not first:
            flash("Ismingizni kiriting", "error")
            return render_template("login.html")
        db = get_db()
        u = db.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
        if u:
            # Shu raqamdan avval hisob ochilgan — o'sha hisobga kiradi,
            # barcha eski buyurtmalari saqlanib qolgan bo'ladi
            db.execute("UPDATE users SET first_name=?, last_name=COALESCE(?,last_name) "
                       "WHERE id=?", (first, last, u["id"]))
            uid = u["id"]
            ocount = db.execute("SELECT COUNT(*) c FROM orders WHERE user_id=?",
                                (uid,)).fetchone()["c"]
            if ocount:
                flash(f"Qaytganingizdan xursandmiz, {first}! "
                      f"{ocount} ta buyurtmangiz joyida turibdi.", "ok")
            else:
                flash(f"Xush kelibsiz, {first}!", "ok")
        else:
            cur = db.execute(
                "INSERT INTO users(phone,first_name,last_name,created_at) VALUES(?,?,?,?)",
                (phone, first, last, datetime.now().isoformat(timespec="seconds")))
            uid = cur.lastrowid
            flash(f"Xush kelibsiz, {first}! Sizga #{uid} ID berildi.", "ok")
        db.commit()
        session.permanent = True
        session["user_id"] = uid
        return redirect(request.args.get("next") or url_for("index"))
    return render_template("login.html")


@app.route("/chiqish")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("index"))


@app.route("/profil")
@login_required
def profile():
    orders = get_db().execute(
        "SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",
        (session["user_id"],)).fetchall()
    return render_template("profile.html", orders=orders)


@app.route("/bildirishnomalar")
@login_required
def notifications_page():
    db = get_db()
    items = db.execute(
        "SELECT * FROM notifications WHERE audience='user' AND user_id=? "
        "ORDER BY id DESC", (session["user_id"],)).fetchall()
    db.execute("UPDATE notifications SET is_read=1 WHERE audience='user' AND user_id=?",
              (session["user_id"],))
    db.commit()
    return render_template("notifications.html", items=items)


# ─────────────────────── Buyurtma ───────────────────────

@app.route("/buyurtma", methods=["GET", "POST"])
@login_required
def order():
    db = get_db()
    kind = request.values.get("kind", "mahsulot")
    item_id = request.values.get("item_id", type=int)

    products = db.execute("SELECT * FROM products WHERE active=1 ORDER BY category,name").fetchall()
    services = db.execute("SELECT * FROM services WHERE active=1 ORDER BY name").fetchall()
    colors = db.execute("SELECT * FROM colors ORDER BY id").fetchall()

    if request.method == "POST":
        kind = request.form.get("kind")
        item_id = request.form.get("item_id", type=int)
        qty = max(request.form.get("quantity", type=float) or 1, 0.1)
        color = request.form.get("color") or None
        address = (request.form.get("address") or "").strip()
        note = (request.form.get("note") or "").strip()

        if not address:
            flash("Yetkazib berish manzilini kiriting — bu maydon majburiy", "error")
            return redirect(url_for("order", kind=kind, item_id=item_id))

        table = "products" if kind == "mahsulot" else "services"
        item = db.execute(f"SELECT * FROM {table} WHERE id=? AND active=1",
                          (item_id,)).fetchone()
        if not item:
            flash("Mahsulot yoki xizmat topilmadi", "error")
            return redirect(url_for("order"))

        unit_price = eff_price(item) if kind == "mahsulot" else item["price"]
        total = round(unit_price * qty, 2)
        cur = db.execute("""INSERT INTO orders(user_id,kind,item_id,item_name,color,quantity,
                      unit,unit_price,total,address,note,created_at)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (session["user_id"], kind, item_id, item["name"], color, qty,
                    item["unit"], unit_price, total, address, note,
                    datetime.now().isoformat(timespec="seconds")))
        oid = cur.lastrowid
        u = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
        notify_admin(f"Yangi buyurtma #{oid}",
                    f"{u['first_name']} — {item['name']} — {fmt_price(total)} so'm")
        db.commit()
        flash("Buyurtmangiz qabul qilindi! Tez orada siz bilan bog'lanamiz.", "ok")
        return redirect(url_for("profile"))

    return render_template("order.html", products=products, services=services,
                           colors=colors, kind=kind, item_id=item_id)


@app.route("/buyurtma/<int:oid>/bekor", methods=["POST"])
@login_required
def order_cancel(oid):
    """Foydalanuvchi o'z buyurtmasini bekor qiladi (faqat hali ish boshlanmagan bo'lsa)."""
    db = get_db()
    o = db.execute("SELECT * FROM orders WHERE id=? AND user_id=?",
                   (oid, session["user_id"])).fetchone()
    if not o:
        abort(404)
    if o["status"] in ("yangi", "qabul"):
        db.execute("UPDATE orders SET status='bekor' WHERE id=?", (oid,))
        notify_admin(f"Buyurtma #{oid} bekor qilindi", "Mijoz tomonidan bekor qilindi")
        db.commit()
        flash(f"Buyurtma #{oid} bekor qilindi", "ok")
    else:
        flash("Bu buyurtma allaqachon jarayonda — bekor qilish uchun biz bilan "
              "telefon orqali bog'laning", "warn")
    return redirect(url_for("profile"))


# ─────────────────────── Admin: kirish ───────────────────────

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        pw = request.form.get("password") or ""
        a = get_db().execute("SELECT * FROM admin WHERE email=?", (email,)).fetchone()
        if a and check_password_hash(a["password_hash"], pw):
            session.permanent = True
            session["admin_id"] = a["id"]
            return redirect(url_for("admin_dashboard"))
        flash("Email yoki parol noto'g'ri", "error")
    return render_template("admin/login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    return redirect(url_for("admin_login"))


# ─────────────────────── Admin: bosh sahifa ───────────────────────

@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    stats = {
        "orders_total": db.execute("SELECT COUNT(*) c FROM orders").fetchone()["c"],
        "orders_new": db.execute("SELECT COUNT(*) c FROM orders WHERE status='yangi'").fetchone()["c"],
        "users": db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"],
        "products": db.execute("SELECT COUNT(*) c FROM products WHERE active=1").fetchone()["c"],
        "services": db.execute("SELECT COUNT(*) c FROM services WHERE active=1").fetchone()["c"],
        "kirim": db.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE ttype='kirim'").fetchone()["s"],
        "chiqim": db.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE ttype='chiqim'").fetchone()["s"],
    }
    stats["balans"] = stats["kirim"] - stats["chiqim"]
    recent = db.execute("""SELECT o.*, u.first_name, u.last_name, u.phone
                           FROM orders o JOIN users u ON u.id=o.user_id
                           ORDER BY o.id DESC LIMIT 8""").fetchall()
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


@app.route("/admin/bildirishnomalar")
@admin_required
def admin_notifications():
    db = get_db()
    items = db.execute(
        "SELECT * FROM notifications WHERE audience='admin' ORDER BY id DESC LIMIT 300").fetchall()
    db.execute("UPDATE notifications SET is_read=1 WHERE audience='admin'")
    db.commit()
    return render_template("admin/notifications.html", items=items)


# ─────────────────────── Admin: buyurtmalar ───────────────────────

@app.route("/admin/buyurtmalar")
@admin_required
def admin_orders():
    st = request.args.get("status", "")
    q = (request.args.get("q") or "").strip()
    db = get_db()
    sql = """SELECT o.*, u.first_name, u.last_name, u.phone
             FROM orders o JOIN users u ON u.id=o.user_id"""
    where, args = [], []
    if st in STATUSES:
        where.append("o.status=?")
        args.append(st)
    if q:
        like = f"%{q}%"
        where.append("""(CAST(o.id AS TEXT)=? OR CAST(u.id AS TEXT)=?
                        OR u.phone LIKE ? OR u.first_name LIKE ?
                        OR COALESCE(u.last_name,'') LIKE ? OR o.item_name LIKE ?)""")
        args += [q, q, like, like, like, like]
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY o.id DESC"
    orders = db.execute(sql, args).fetchall()
    return render_template("admin/orders.html", orders=orders, st=st, q=q)


@app.route("/admin/buyurtma/<int:oid>/status", methods=["POST"])
@admin_required
def admin_order_status(oid):
    st = request.form.get("status")
    if st not in STATUSES:
        abort(400)
    db = get_db()
    o = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        abort(404)
    db.execute("UPDATE orders SET status=? WHERE id=?", (st, oid))
    # Yetkazildi bo'lsa — avtomatik kirim (takror yozmaslik uchun tekshiramiz)
    if st == "yetkazildi" and o["total"] > 0:
        exists = db.execute("SELECT 1 FROM transactions WHERE order_id=?", (oid,)).fetchone()
        if not exists:
            db.execute("""INSERT INTO transactions(ttype,amount,description,order_id,created_at)
                          VALUES('kirim',?,?,?,?)""",
                       (o["total"], f"Buyurtma #{oid} — {o['item_name']}", oid,
                        datetime.now().isoformat(timespec="seconds")))
    if st != o["status"]:
        notify_user(o["user_id"], f"Buyurtma #{oid} holati yangilandi",
                   f"Yangi holat: {STATUSES[st]} — {o['item_name']}")
    db.commit()
    flash(f"Buyurtma #{oid} holati yangilandi", "ok")
    return redirect(request.referrer or url_for("admin_orders"))


# ─────────────────────── Admin: mahsulotlar ───────────────────────

@app.route("/admin/mahsulotlar")
@admin_required
def admin_products():
    items = get_db().execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    return render_template("admin/products.html", items=items)


@app.route("/admin/mahsulot/yangi", methods=["GET", "POST"])
@app.route("/admin/mahsulot/<int:pid>", methods=["GET", "POST"])
@admin_required
def admin_product_form(pid=None):
    db = get_db()
    p = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone() if pid else None
    if pid and not p:
        abort(404)
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        cat = request.form.get("category")
        desc = (request.form.get("description") or "").strip()
        price = request.form.get("price", type=float) or 0
        unit = request.form.get("unit") or "dona"
        discount = min(max(request.form.get("discount", type=int) or 0, 0), 90)
        active = 1 if request.form.get("active") else 0
        img = save_image_b64(request.files.get("image"))
        if not name or cat not in CATEGORIES:
            flash("Nomi va kategoriya to'ldirilishi shart", "error")
        else:
            if p:
                db.execute("""UPDATE products SET name=?,category=?,description=?,
                              price=?,unit=?,discount=?,active=?,image_data=COALESCE(?,image_data)
                              WHERE id=?""",
                           (name, cat, desc, price, unit, discount, active, img, pid))
            else:
                db.execute("""INSERT INTO products(name,category,description,price,unit,
                              discount,active,image_data,created_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                           (name, cat, desc, price, unit, discount, active, img,
                            datetime.now().isoformat(timespec="seconds")))
            db.commit()
            flash("Saqlandi", "ok")
            return redirect(url_for("admin_products"))
    return render_template("admin/product_form.html", p=p)


@app.route("/admin/mahsulot/<int:pid>/ochir", methods=["POST"])
@admin_required
def admin_product_delete(pid):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (pid,))
    db.commit()
    flash("Mahsulot o'chirildi", "ok")
    return redirect(url_for("admin_products"))


# ─────────────────────── Admin: xizmatlar ───────────────────────

@app.route("/admin/xizmatlar", methods=["GET", "POST"])
@admin_required
def admin_services():
    db = get_db()
    if request.method == "POST":
        sid = request.form.get("sid", type=int)
        name = (request.form.get("name") or "").strip()
        desc = (request.form.get("description") or "").strip()
        price = request.form.get("price", type=float) or 0
        unit = request.form.get("unit") or "xizmat"
        active = 1 if request.form.get("active") else 0
        if name:
            if sid:
                db.execute("""UPDATE services SET name=?,description=?,price=?,unit=?,active=?
                              WHERE id=?""", (name, desc, price, unit, active, sid))
            else:
                db.execute("""INSERT INTO services(name,description,price,unit,active)
                              VALUES(?,?,?,?,?)""", (name, desc, price, unit, active))
            db.commit()
            flash("Saqlandi", "ok")
        return redirect(url_for("admin_services"))
    items = db.execute("SELECT * FROM services ORDER BY id DESC").fetchall()
    return render_template("admin/services.html", items=items)


@app.route("/admin/xizmat/<int:sid>/ochir", methods=["POST"])
@admin_required
def admin_service_delete(sid):
    db = get_db()
    db.execute("DELETE FROM services WHERE id=?", (sid,))
    db.commit()
    flash("Xizmat o'chirildi", "ok")
    return redirect(url_for("admin_services"))


# ─────────────────────── Admin: ranglar ───────────────────────

@app.route("/admin/ranglar", methods=["GET", "POST"])
@admin_required
def admin_colors():
    db = get_db()
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        hx = request.form.get("hex") or "#ffffff"
        if name:
            db.execute("INSERT INTO colors(name,hex) VALUES(?,?)", (name, hx))
            db.commit()
            flash("Rang qo'shildi", "ok")
        return redirect(url_for("admin_colors"))
    items = db.execute("SELECT * FROM colors ORDER BY id").fetchall()
    return render_template("admin/colors.html", items=items)


@app.route("/admin/rang/<int:cid>/ochir", methods=["POST"])
@admin_required
def admin_color_delete(cid):
    db = get_db()
    db.execute("DELETE FROM colors WHERE id=?", (cid,))
    db.commit()
    return redirect(url_for("admin_colors"))


# ─────────────────────── Admin: moliya (kirim/chiqim) ───────────────────────

@app.route("/admin/moliya", methods=["GET", "POST"])
@admin_required
def admin_finance():
    db = get_db()
    if request.method == "POST":
        ttype = request.form.get("ttype")
        amount = request.form.get("amount", type=float) or 0
        desc = (request.form.get("description") or "").strip()
        if ttype in ("kirim", "chiqim") and amount > 0:
            db.execute("""INSERT INTO transactions(ttype,amount,description,created_at)
                          VALUES(?,?,?,?)""",
                       (ttype, amount, desc, datetime.now().isoformat(timespec="seconds")))
            db.commit()
            flash("Yozuv qo'shildi", "ok")
        return redirect(url_for("admin_finance"))
    items = db.execute("SELECT * FROM transactions ORDER BY id DESC").fetchall()
    kirim = db.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE ttype='kirim'").fetchone()["s"]
    chiqim = db.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE ttype='chiqim'").fetchone()["s"]
    return render_template("admin/finance.html", items=items, kirim=kirim,
                           chiqim=chiqim, balans=kirim - chiqim)


@app.route("/admin/moliya/<int:tid>/ochir", methods=["POST"])
@admin_required
def admin_finance_delete(tid):
    db = get_db()
    db.execute("DELETE FROM transactions WHERE id=?", (tid,))
    db.commit()
    return redirect(url_for("admin_finance"))


# ─────────────────────── Admin: foydalanuvchilar ───────────────────────

@app.route("/admin/foydalanuvchilar")
@admin_required
def admin_users():
    q = (request.args.get("q") or "").strip()
    db = get_db()
    sql = """SELECT u.*,
             (SELECT COUNT(*) FROM orders o WHERE o.user_id=u.id) ocount,
             (SELECT COALESCE(SUM(total),0) FROM orders o
              WHERE o.user_id=u.id AND o.status='yetkazildi') spent
             FROM users u"""
    args = []
    if q:
        like = f"%{q}%"
        # ID aniq, telefon/ism/familiya qisman mos kelishi bo'yicha qidiradi
        sql += """ WHERE CAST(u.id AS TEXT)=? OR u.phone LIKE ?
                   OR u.first_name LIKE ? OR COALESCE(u.last_name,'') LIKE ?"""
        args = [q.lstrip('#'), like, like, like]
    sql += " ORDER BY u.id DESC"
    users = db.execute(sql, args).fetchall()
    return render_template("admin/users.html", users=users, q=q)


@app.route("/admin/foydalanuvchi/<int:uid>")
@admin_required
def admin_user_detail(uid):
    db = get_db()
    u = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        abort(404)
    orders = db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",
                        (uid,)).fetchall()
    return render_template("admin/user_detail.html", u=u, orders=orders)


# ─────────────────────── Admin: sozlamalar ───────────────────────

@app.route("/admin/sozlamalar", methods=["GET", "POST"])
@admin_required
def admin_settings():
    db = get_db()
    if request.method == "POST":
        form = request.form.get("form")
        if form == "site":
            for key in ("site_name", "tagline", "phone1", "phone2", "telegram1",
                        "telegram2", "telegram_channel", "instagram",
                        "address", "work_hours", "delivery_info", "about"):
                set_setting(key, (request.form.get(key) or "").strip())
            db.commit()
            flash("Sayt sozlamalari saqlandi", "ok")
        elif form == "admin":
            email = (request.form.get("email") or "").strip().lower()
            pw = request.form.get("password") or ""
            pw2 = request.form.get("password2") or ""
            a = db.execute("SELECT * FROM admin WHERE id=?",
                           (session["admin_id"],)).fetchone()
            if email:
                db.execute("UPDATE admin SET email=? WHERE id=?", (email, a["id"]))
            if pw:
                if pw != pw2:
                    flash("Parollar mos kelmadi", "error")
                    return redirect(url_for("admin_settings"))
                if len(pw) < 6:
                    flash("Parol kamida 6 belgidan iborat bo'lsin", "error")
                    return redirect(url_for("admin_settings"))
                db.execute("UPDATE admin SET password_hash=? WHERE id=?",
                           (generate_password_hash(pw), a["id"]))
            db.commit()
            flash("Admin ma'lumotlari yangilandi", "ok")
        return redirect(url_for("admin_settings"))
    a = db.execute("SELECT * FROM admin WHERE id=?", (session["admin_id"],)).fetchone()
    return render_template("admin/settings.html", admin=a)


# ─────────────────────── Xatolar ───────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


init_db()
app.secret_key = get_or_create_secret_key()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)