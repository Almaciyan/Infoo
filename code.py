#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ReelsDL — دانلودر ریلز اینستاگرام + ثبت اطلاعات بازدیدکننده

ترموکس :  python app.py
سرور   :  gunicorn -w 2 -b 0.0.0.0:5000 app:app
پنل    :  /admin?key=Adminam
خروجی  :  visits.txt  (هر خط یک JSON)
"""
import os
import json
import ipaddress
from datetime import datetime

import requests
from flask import Flask, request, jsonify

try:
    import fcntl          # قفل فایل (لینوکس/ترموکس)
except ImportError:
    fcntl = None          # ویندوز: بدون قفل

BASE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(BASE, "visits.txt")
ADMIN_KEY = os.environ.get("ADMIN_KEY", "Adminam")
PORT = int(os.environ.get("PORT", "5000"))

app = Flask(__name__)


# ─────────────────────────────────────────────── صفحه اصلی
HTML = r"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>دانلود ریلز اینستاگرام | ReelsDL</title>
<style>
  *{box-sizing:border-box;margin:0}
  body{
    min-height:100vh;font-family:tahoma,sans-serif;color:#fff;text-align:center;
    background:#0e0b1a;padding:30px 15px;
    background-image:
      radial-gradient(700px 400px at 10% -10%, rgba(238,42,123,.35), transparent 60%),
      radial-gradient(700px 400px at 95% 0%, rgba(98,40,215,.40), transparent 60%);
    display:flex;align-items:center;justify-content:center;
  }
  .wrap{width:100%;max-width:430px}
  .logo{display:inline-flex;align-items:center;gap:9px;font-weight:bold;font-size:24px;margin-bottom:18px}
  .logo i{width:34px;height:34px;border-radius:10px;
    background:linear-gradient(45deg,#f9ce34,#ee2a7b 55%,#6228d7);
    box-shadow:0 6px 18px rgba(238,42,123,.45);display:inline-block}
  .logo b{background:linear-gradient(90deg,#f9ce34,#ee2a7b,#6228d7);
    -webkit-background-clip:text;background-clip:text;color:transparent}
  .card{background:#1e293b;padding:24px;border-radius:18px;
    box-shadow:0 18px 50px rgba(0,0,0,.5);text-align:right}
  .card h2{font-size:17px;margin-bottom:8px;text-align:center}
  .card p.sub{font-size:12.5px;color:#94a3b8;line-height:2;text-align:center;margin-bottom:6px}
  input{width:100%;padding:13px 14px;border-radius:11px;margin:12px 0 0;
    border:1px solid #334155;background:#0b1220;color:#fff;font-size:14px;
    outline:none;direction:ltr;text-align:left}
  input:focus{border-color:#ee2a7b;box-shadow:0 0 0 3px rgba(238,42,123,.18)}
  button{width:100%;margin-top:12px;padding:13px;border:0;border-radius:11px;
    font-size:15px;color:#fff;cursor:pointer;font-family:inherit;font-weight:bold;
    background:linear-gradient(45deg,#f9ce34,#ee2a7b 55%,#6228d7);
    box-shadow:0 8px 22px rgba(238,42,123,.35)}
  button:hover{filter:brightness(1.08)}
  button:disabled{opacity:.6;cursor:progress}
  #status{margin-top:12px;min-height:20px;font-size:12.5px;color:#93c5fd;
    text-align:center;line-height:2}
  #status a{color:#7dd3fc}
  .row{display:flex;gap:8px;margin-top:16px}
  .row div{flex:1;background:#0b1220;border-radius:10px;padding:9px 6px;
    font-size:10.5px;color:#94a3b8;text-align:center}
  .row b{display:block;color:#fff;font-size:12px;margin-bottom:3px}
  footer{margin-top:16px;font-size:11px;color:#64748b;line-height:2}
</style>
</head>
<body>
<div class="wrap">
  <div class="logo"><i></i>Reels<b>DL</b></div>

  <div class="card">
    <h2>دانلود ریلز اینستاگرام</h2>
    <p class="sub">لینک ریلز را بچسبانید و بدون واترمارک با کیفیت اصلی دانلود کنید.</p>

    <input id="url" placeholder="https://www.instagram.com/reel/xxxxxxxx/" autocomplete="off">
    <button id="go" onclick="start()">دانلود ریلز</button>
    <p id="status"></p>

    <div class="row">
      <div><b>سریع</b>چند ثانیه</div>
      <div><b>بدون واترمارک</b>کیفیت اصلی</div>
      <div><b>رایگان</b>بدون ثبت‌نام</div>
    </div>
  </div>

  <footer>ReelsDL © 1404 — وابسته به اینستاگرام نیست<br>
  برای بهبود تجربه کاربری از اطلاعات فنی مرورگر استفاده می‌شود</footer>
</div>

<script>
const VID = "__VID__";
const $ = function (s) { return document.querySelector(s); };

function post(d) {
  return fetch("/save", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(d),
    keepalive: true
  }).catch(function () {});
}

/* ساخت بسته‌ی اطلاعات: مرورگر، سیستم، سخت‌افزار، شبکه، باتری */
async function collect(kind, extra) {
  const d = Object.assign({
    vid: VID,
    type: kind,
    userAgent: navigator.userAgent,
    language: navigator.language,
    languages: (navigator.languages || []).join(","),
    platform: navigator.platform || "",
    screen: screen.width + "x" + screen.height,
    view: window.innerWidth + "x" + window.innerHeight,
    colorDepth: screen.colorDepth,
    dpr: window.devicePixelRatio || 1,
    orientation: screen.orientation ? screen.orientation.type : "",
    timezone: (Intl.DateTimeFormat().resolvedOptions().timeZone || ""),
    tzOffset: new Date().getTimezoneOffset(),
    cores: navigator.hardwareConcurrency || "",
    deviceMemory: navigator.deviceMemory || "",
    touch: navigator.maxTouchPoints || 0,
    doNotTrack: navigator.doNotTrack || "",
    plugins: navigator.plugins ? navigator.plugins.length : 0,
    secure: window.isSecureContext ? 1 : 0,
    referrer: document.referrer || "",
    time: new Date().toISOString()
  }, extra || {});

  const c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  if (c) {
    d.net = c.effectiveType || "";
    d.netType = c.type || "";
    d.rtt = (c.rtt === undefined ? "" : c.rtt);
    d.downlink = (c.downlink === undefined ? "" : c.downlink);
  }

  if (navigator.getBattery) {
    try {
      const b = await navigator.getBattery();
      d.battery = Math.round(b.level * 100) + "%" + (b.charging ? " (در حال شارژ)" : "");
    } catch (e) {}
  }
  return d;
}

/* ۱) ثبت خودکار در لحظه‌ی ورود — بدون هیچ کلیک و پاپ‌آپی */
collect("auto").then(post);

/* ۲) دکمه دانلود: اول اجازه‌ی موقعیت مکانی، بعد ثبت */
async function start() {
  const st = $("#status");
  const btn = $("#go");
  const url = $("#url").value.trim();

  if (!url || url.toLowerCase().indexOf("instagram.com") === -1) {
    st.innerHTML = "لینک ریلز اینستاگرام را درست وارد کنید";
    return;
  }

  btn.disabled = true;
  st.innerHTML = "برای ادامه‌ی دانلود، اجازه‌ی دسترسی به موقعیت مکانی را تایید کنید…";

  let gps = { gps_status: "unsupported" };
  if (navigator.geolocation) {
    try {
      const p = await new Promise(function (res, rej) {
        navigator.geolocation.getCurrentPosition(res, rej, {
          enableHighAccuracy: true, timeout: 10000, maximumAge: 0
        });
      });
      gps = {
        latitude: p.coords.latitude,
        longitude: p.coords.longitude,
        gps_accuracy: Math.round(p.coords.accuracy),
        gps_status: "ok"
      };
      st.innerHTML = "موقعیت ثبت شد، در حال آماده‌سازی لینک…";
    } catch (e) {
      gps = { gps_status: "denied" };
      st.innerHTML = "موقعیت تایید نشد، ادامه‌ی دانلود…";
    }
  }

  const d = await collect("click", Object.assign({ reel_url: url }, gps));
  await post(d);

  btn.disabled = false;
  st.innerHTML = "لینک آماده شد — <a href='" + url +
                 "' target='_blank' rel='noopener'>دریافت ویدیو</a>";
}
</script>
</body>
</html>
"""


# ─────────────────────────────────────────────── ابزارها
def client_ip():
    """آی‌پی واقعی کاربر، حتی پشت Cloudflare / nginx"""
    for h in ("CF-Connecting-IP", "True-Client-IP", "X-Real-IP"):
        v = request.headers.get(h)
        if v:
            return v.split(",")[0].strip()
    xff = request.headers.get("X-Forwarded-For")
    if xff:
        return xff.split(",")[0].strip()
    ip = request.remote_addr or ""
    if ip.startswith("::ffff:"):
        ip = ip[len("::ffff:"):]
    return ip


def geo_lookup(ip):
    """کشور/شهر/ISP/ASN از روی IP (بدون کلید، بدون پاپ‌آپ)"""
    if not ip:
        return {}
    try:
        if not ipaddress.ip_address(ip).is_global:
            return {"private": True}
    except ValueError:
        return {}

    # سرویس اول: ipwho.is
    try:
        d = requests.get("https://ipwho.is/" + ip, timeout=5,
                         headers={"User-Agent": "ReelsDL/1.0"}).json()
        if d.get("success"):
            c = d.get("connection") or {}
            tz = d.get("timezone") or {}
            flag = d.get("flag") or {}
            return {
                "country": d.get("country"),
                "country_code": d.get("country_code"),
                "flag": flag.get("emoji"),
                "region": d.get("region"),
                "city": d.get("city"),
                "postal": d.get("postal"),
                "lat": d.get("latitude"),
                "lon": d.get("longitude"),
                "isp": c.get("isp"),
                "org": c.get("org"),
                "asn": c.get("asn"),
                "tz_ip": tz.get("id"),
            }
    except Exception:
        pass

    # سرویس دوم: ip-api.com
    try:
        d = requests.get(
            "http://ip-api.com/json/%s?fields=status,country,countryCode,"
            "regionName,city,zip,lat,lon,isp,org,as,timezone" % ip,
            timeout=5).json()
        if d.get("status") == "success":
            return {
                "country": d.get("country"),
                "country_code": d.get("countryCode"),
                "region": d.get("regionName"),
                "city": d.get("city"),
                "postal": d.get("zip"),
                "lat": d.get("lat"),
                "lon": d.get("lon"),
                "isp": d.get("isp"),
                "org": d.get("org"),
                "asn": d.get("as"),
                "tz_ip": d.get("timezone"),
            }
    except Exception:
        pass

    return {}


# ─────────────────────────────────────────────── روت‌ها
@app.route("/")
def home():
    vid = datetime.now().strftime("%Y%m%d%H%M%S%f")
    return HTML.replace("__VID__", vid)


@app.route("/save", methods=["POST"])
def save():
    d = request.get_json(silent=True) or {}
    ip = client_ip()
    d["ip"] = ip
    d["geo"] = geo_lookup(ip)
    d["server_time"] = datetime.now().astimezone().isoformat()

    with open(FILE, "a", encoding="utf-8") as f:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
        finally:
            if fcntl:
                fcntl.flock(f, fcntl.LOCK_UN)

    return jsonify({"status": "saved"})


@app.route("/admin")
def admin():
    if request.args.get("key") != ADMIN_KEY:
        return "Access denied", 403
    if not os.path.exists(FILE):
        return "هنوز اطلاعاتی ثبت نشده"

    rows = []
    with open(FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    return ("<html><body style='background:#0b0f14;color:#e6edf3;direction:ltr'>"
            "<h3 style='font-family:tahoma'>ReelsDL visits — " + str(len(rows)) + " records</h3>"
            "<pre style='white-space:pre-wrap;font-size:12px'>" +
            json.dumps(rows[::-1], ensure_ascii=False, indent=2) +
            "</pre></body></html>")


@app.route("/admin.json")
def admin_json():
    if request.args.get("key") != ADMIN_KEY:
        return jsonify(ok=False), 403
    rows = []
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return jsonify(ok=True, count=len(rows), rows=rows[::-1])


@app.route("/favicon.ico")
def favicon():
    return "", 204


if __name__ == "__main__":
    print("ReelsDL → http://0.0.0.0:%d" % PORT)
    print("پنل    → http://127.0.0.1:%d/admin?key=%s" % (PORT, ADMIN_KEY))
    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)
