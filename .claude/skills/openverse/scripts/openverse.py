#!/usr/bin/env python3
"""Cari dan unduh gambar atau suara stok berlisensi bebas dari Openverse.

  openverse.py status
  openverse.py cari gambar "kitchen table" [--jumlah 8] [--rasio tall]
  openverse.py cari suara "door knock" [--maks-detik 5] [--lisensi cc0,pdm]
  openverse.py ambil suara <id> --nama ketuk-pintu

Tanpa akun, Openverse hanya memberi 10 pencarian per hari per IP. Dengan OPENVERSE_CLIENT_ID dan
OPENVERSE_CLIENT_SECRET (akun gratis) batasnya jauh lebih longgar.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = os.environ.get("OPENVERSE_API", "https://api.openverse.org/v1").rstrip("/")
UA = "openverse-skill/1.0"
JENIS = {"gambar": "images", "suara": "audio"}
# hanya lisensi yang boleh dipakai komersial dan diubah; by-sa mewajibkan karya turunan berlisensi sama
LISENSI = ("cc0", "pdm", "by")
AKHIRAN = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif",
           "image/svg+xml": ".svg", "audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/ogg": ".ogg",
           "application/ogg": ".ogg", "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/flac": ".flac",
           "audio/x-flac": ".flac", "audio/mp4": ".m4a"}
ROOT = Path(__file__).resolve().parents[4]
STOK = Path(os.environ.get("OPENVERSE_STOK", ROOT / "studio/public/private/stok"))
# di luar repo; token berlaku berjam-jam dan permintaan token sendiri dibatasi
TOKEN = Path.home() / ".cache/openverse-token.json"


def buka(url, data=None, token=None):
    h = {"User-Agent": UA}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=60)


def token():
    cid, sec = os.environ.get("OPENVERSE_CLIENT_ID"), os.environ.get("OPENVERSE_CLIENT_SECRET")
    if not (cid and sec):
        return None
    t = baca(TOKEN)
    if t.get("id") != cid or t.get("sampai", 0) < time.time() + 60:
        isi = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": cid, "client_secret": sec})
        try:
            with buka(f"{API}/auth_tokens/token/", isi.encode()) as r:
                d = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                sys.exit("Openverse membatasi permintaan token (HTTP 429). Tunggu semenit, lalu ulangi.")
            sys.exit(f"Akun Openverse ditolak (HTTP {e.code}). Periksa OPENVERSE_CLIENT_ID dan OPENVERSE_CLIENT_SECRET.")
        except (urllib.error.URLError, TimeoutError) as e:
            sys.exit(f"Openverse tidak bisa dihubungi: {e}")
        t = {"id": cid, "token": d["access_token"], "sampai": time.time() + d.get("expires_in", 0)}
        TOKEN.parent.mkdir(parents=True, exist_ok=True)
        TOKEN.touch(mode=0o600)
        simpan(TOKEN, t)
    return t["token"]


def api(path, **q):
    url = f"{API}/{path}" + ("?" + urllib.parse.urlencode(q) if q else "")
    try:
        with buka(url, token=token()) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            sys.exit("Kuota Openverse habis (HTTP 429). " + (
                "Coba lagi nanti." if token() else
                "Tanpa akun hanya 10 pencarian per hari per IP, dan IP sesi cloud dipakai bersama. "
                "Isi OPENVERSE_CLIENT_ID dan OPENVERSE_CLIENT_SECRET di pengaturan environment."))
        sys.exit(f"Openverse menjawab HTTP {e.code}: {e.read()[:300].decode(errors='replace')}")
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit(f"Openverse tidak bisa dihubungi: {e}")


def cache(jenis):
    return STOK / f".hasil-{jenis}.json"


def baca(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def simpan(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def cari(a):
    lis = [x.strip() for x in a.lisensi.split(",")]
    if set(lis) - set(LISENSI):
        sys.exit(f"Lisensi yang boleh hanya: {', '.join(LISENSI)}")
    q = {"q": a.kata, "license": ",".join(lis), "page_size": 20, "mature": "false"}
    if a.rasio:
        q["aspect_ratio"] = a.rasio
    hasil = api(f"{JENIS[a.jenis]}/", **q)["results"]
    if a.maks_detik:
        hasil = [r for r in hasil if r.get("duration") and r["duration"] <= a.maks_detik * 1000]
    hasil = hasil[:a.jumlah]
    # disimpan supaya `ambil` tidak memakai kuota lagi
    simpan(cache(a.jenis), {**baca(cache(a.jenis)), **{r["id"]: r for r in hasil}})
    for r in hasil:
        ukur = f"{r['duration'] / 1000:.1f} dtk" if r.get("duration") else f"{r.get('width')}x{r.get('height')}"
        print(f"{r['id']}  {r['license']:4} {ukur:>10}  {r.get('title')} - {r.get('creator')} ({r.get('source')})")
        print(f"    {r.get('foreign_landing_url')}")
    if not hasil:
        print("Tidak ada hasil. Pakai kata Inggris yang pendek, atau longgarkan --maks-detik.")


def ambil(a):
    if not re.fullmatch(r"[0-9a-f-]{36}", a.id):
        sys.exit("Id harus dari hasil `cari`.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.nama):
        sys.exit("Nama hanya huruf kecil, angka, dan tanda hubung, tanpa akhiran.")
    r = baca(cache(a.jenis)).get(a.id) or api(f"{JENIS[a.jenis]}/{a.id}/")
    if r["license"] not in LISENSI:
        sys.exit(f"Ditolak: lisensi {r['license']} tidak aman untuk video yang diubah dan dimonetisasi.")
    if not r["url"].startswith(("https://", "http://")):
        sys.exit("Alamat berkas tidak wajar.")
    folder = STOK / a.jenis
    try:
        with buka(r["url"]) as f:
            tipe, isi = f.headers.get_content_type(), f.read()
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit(f"Unduhan gagal: {e}")
    if tipe not in AKHIRAN or not isi:
        sys.exit(f"Bukan berkas media ({tipe}). Pilih hasil lain.")
    tujuan = folder / (a.nama + AKHIRAN[tipe])
    if tujuan.exists():
        sys.exit(f"{tujuan} sudah ada. Pakai nama lain.")
    folder.mkdir(parents=True, exist_ok=True)
    tujuan.write_bytes(isi)
    kredit = baca(STOK / "kredit.json")
    kredit[f"{a.jenis}/{tujuan.name}"] = {
        "judul": r.get("title"), "pembuat": r.get("creator"), "lisensi": r["license"],
        "url_lisensi": r.get("license_url"), "sumber": r.get("foreign_landing_url"), "id": a.id,
        "wajib_kredit": r["license"] == "by", "atribusi": r.get("attribution")}
    simpan(STOK / "kredit.json", kredit)
    print(f"{tujuan} ({len(isi) // 1024} KB, {r['license']})")
    if r["license"] == "by":
        print(f"WAJIB ditulis di keterangan unggahan: {r.get('attribution')}")


def status(_):
    print("akun   :", "ada, diterima" if token() else "tidak ada (10 pencarian per hari per IP)")
    print("stok   :", STOK)
    print("berkas :", len(baca(STOK / "kredit.json")))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(required=True)
    s.add_parser("status").set_defaults(f=status)
    c = s.add_parser("cari")
    c.add_argument("jenis", choices=JENIS)
    c.add_argument("kata")
    c.add_argument("--jumlah", type=int, default=8)
    c.add_argument("--lisensi", default=",".join(LISENSI))
    c.add_argument("--rasio", choices=["tall", "wide", "square"])
    c.add_argument("--maks-detik", type=float)
    c.set_defaults(f=cari)
    g = s.add_parser("ambil")
    g.add_argument("jenis", choices=JENIS)
    g.add_argument("id")
    g.add_argument("--nama", required=True)
    g.set_defaults(f=ambil)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
