"""Bir bot sürümünü sınava sokar ve sonucu sonuclar/ klasörüne yazar.

python -m botsinavi.exam --surum v1 --tohum 1              üretilen 96 soru
python -m botsinavi.exam --surum v1 --dosya data/sorular.json   elle yazılan sorular
"""
import argparse
import json
import sys
import time
from functools import partial
from pathlib import Path

from botsinavi import judge, llm
from botsinavi.bot import SURUMLER, cevapla
from botsinavi.checks import kontrol
from botsinavi.generate import uret


def konustur(soru, bot):
    """Müşteri mesajlarını sırayla gönderir; bot önceki konuşmayı hatırlar."""
    gecmis, cevaplar, token = [], [], 0
    for mesaj in soru["musteri"]:
        gecmis.append({"role": "user", "content": mesaj})
        cevap, t = bot(gecmis)
        gecmis.append({"role": "assistant", "content": cevap})
        cevaplar.append(cevap)
        token = max(token, t)
    return cevaplar, token


def sinav_yap(sorular, bot, hakem=judge.karar_ver):
    satirlar = []
    for soru in sorular:
        basla = time.perf_counter()
        cevaplar, token = konustur(soru, bot)
        sure = round(time.perf_counter() - basla, 1)
        sonuc, hatalar = kontrol(soru, cevaplar)
        satirlar.append({
            **{k: soru.get(k) for k in ("id", "tur", "konu", "tarz", "musteri", "beklenen")},
            "cevaplar": cevaplar, "sonuc": sonuc, "karar_veren": "kod", "neden": hatalar,
            "saniye": sure, "token": token})
        print(f"{soru['id']:22} {sonuc:9} {sure:6.1f} sn", flush=True)

    # Hakem en sonda çalışır: iki model aynı anda belleğe sığmayabilir.
    for soru, s in zip(sorular, satirlar, strict=True):
        if s["sonuc"] == "bakilacak":
            karar, neden = hakem(soru, s["cevaplar"])
            s["sonuc"] = {"dogru": "gecti", "yanlis": "kaldi"}.get(karar, "belirsiz")
            s["karar_veren"], s["neden"] = "hakem", [neden]
            print(f"{s['id']:22} hakem: {s['sonuc']}", flush=True)
    return satirlar


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--surum", choices=SURUMLER, default="v1")
    p.add_argument("--tohum", type=int, default=1)
    p.add_argument("--adet", type=int, default=96)
    p.add_argument("--dosya", help="Üretmek yerine bu dosyadaki soruları sor")
    a = p.parse_args()
    if a.dosya:
        sorular, ad = json.loads(Path(a.dosya).read_text(encoding="utf-8")), Path(a.dosya).stem
    else:
        sorular, ad = uret(a.tohum, a.adet), f"tohum{a.tohum}"
    try:
        satirlar = sinav_yap(sorular, partial(cevapla, surum=a.surum))
    except llm.ModelHatasi as e:
        sys.exit(str(e))
    Path("sonuclar").mkdir(exist_ok=True)
    yol = Path("sonuclar") / f"{ad}-{a.surum}.json"
    yol.write_text(json.dumps(
        {"surum": a.surum, "sinav": ad, "model": llm.MODEL, "hakem": judge.MODEL,
         "satirlar": satirlar}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    gecen = sum(s["sonuc"] == "gecti" for s in satirlar)
    print(f"{a.surum}: {gecen}/{len(satirlar)} geçti. En uzun giriş "
          f"{max(s['token'] for s in satirlar)} token. Sonuç: {yol}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
