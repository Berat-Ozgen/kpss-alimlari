#!/usr/bin/env python3
"""Tarama 20 dakikada bir çalışır. Her seferinde yalnızca saat bilgisi değiştiyse depoya kayıt yapmamak için:
yalnızca data.json'daki zaman bilgisi değiştiyse ve son kayıt 3 saatten yeniyse 0 döner (= kayda gerek yok),
aksi halde 1. Site yine en güncel haliyle yayımlanır; yalnızca depoya gereksiz kayıt düşülmez."""
import json
import subprocess
import sys
import time


def oku_head(yol):
    try:
        return json.loads(subprocess.run(["git", "show", f"HEAD:{yol}"], capture_output=True, text=True, check=True).stdout)
    except Exception:
        return None


def main():
    degisen = subprocess.run(["git", "diff", "--cached", "--name-only"], capture_output=True, text=True).stdout.split()
    if any(f != "data.json" for f in degisen):
        return 1   # takip/görülen/RSS/tablo metni değişti: kaydet
    eski = oku_head("data.json")
    try:
        yeni = json.load(open("data.json", encoding="utf-8"))
    except Exception:
        return 1
    if not eski or eski.get("ilanlar") != yeni.get("ilanlar"):
        return 1
    if eski.get("durum", {}).get("kaynaklar") != yeni.get("durum", {}).get("kaynaklar"):
        return 1
    son = int(subprocess.run(["git", "log", "-1", "--format=%ct"], capture_output=True, text=True).stdout.strip() or 0)
    return 0 if time.time() - son < 3 * 3600 else 1


if __name__ == "__main__":
    sys.exit(main())
