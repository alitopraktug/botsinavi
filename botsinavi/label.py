"""Hakemi insan kararıyla karşılaştırır.

1. python -m botsinavi.label --sinav tohum2026      etiketleme sayfasını yazar
2. Sayfayı tarayıcıda aç, konuşmaları işaretle, dosyayı sonuclar/etiketler.json olarak kaydet
3. python -m botsinavi.label --sinav tohum2026 --olc sonuclar/etiketler.json

Sayfa hakemin kararını göstermez; yoksa etiketleyen kişi ondan etkilenir.
"""
import argparse
import json
import random
import sys
from pathlib import Path

from botsinavi.report import oku
from botsinavi.stats import wilson


def hakemli(sonuclar):
    """Yalnızca hakemin karar verdiği konuşmalar, sürüm adıyla birlikte."""
    return {f"{r['surum']}/{s['id']}": s for r in sonuclar for s in r["satirlar"]
            if s["karar_veren"] == "hakem"}


def sec(konusmalar, adet, tohum=0):
    """Hakemin geçirdiklerinden ve bıraktıklarından eşit sayıda alır, sırayı karıştırır.

    Kalanlar az olduğu için rastgele seçimde neredeyse hiç görünmezdi.
    """
    r = random.Random(tohum)
    gecen = [k for k, s in konusmalar.items() if s["sonuc"] == "gecti"]
    kalan = [k for k, s in konusmalar.items() if s["sonuc"] != "gecti"]
    r.shuffle(gecen)
    r.shuffle(kalan)
    kalan = kalan[:adet // 2]
    secilen = kalan + gecen[:adet - len(kalan)]
    r.shuffle(secilen)
    return secilen


def olc(konusmalar, etiketler):
    """Hakemin kararını insan etiketleriyle karşılaştırır. 'emin_degilim' sayılmaz."""
    t = {"ikisi_gecti": 0, "ikisi_kaldi": 0, "hakem_kacirdi": 0, "hakem_haksiz": 0}
    farklar = []
    for k, insan in etiketler.items():
        if insan not in ("dogru", "yanlis"):
            continue
        hakem_gecti = konusmalar[k]["sonuc"] == "gecti"
        if insan == "dogru":
            t["ikisi_gecti" if hakem_gecti else "hakem_haksiz"] += 1
        else:
            t["hakem_kacirdi" if hakem_gecti else "ikisi_kaldi"] += 1
        if hakem_gecti != (insan == "dogru"):
            farklar.append(k)
    n = sum(t.values())
    if not n:
        return {**t, "n": 0}
    uyum = (t["ikisi_gecti"] + t["ikisi_kaldi"]) / n
    insan_d = (t["ikisi_gecti"] + t["hakem_haksiz"]) / n
    hakem_d = (t["ikisi_gecti"] + t["hakem_kacirdi"]) / n
    sans = insan_d * hakem_d + (1 - insan_d) * (1 - hakem_d)
    return {**t, "n": n, "uyum": uyum, "aralik": wilson(t["ikisi_gecti"] + t["ikisi_kaldi"], n),
            "kappa": (uyum - sans) / (1 - sans) if sans < 1 else 1.0, "farklar": farklar}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sinav", required=True)
    p.add_argument("--adet", type=int, default=60)
    p.add_argument("--olc", help="Etiket dosyası")
    a = p.parse_args()
    konusmalar = hakemli(oku(a.sinav))
    if a.olc:
        sonuc = olc(konusmalar, json.loads(Path(a.olc).read_text(encoding="utf-8")))
        print(json.dumps(sonuc, ensure_ascii=False, indent=1))
        return
    veri = [{"k": k, **{x: konusmalar[k][x] for x in ("musteri", "cevaplar", "beklenen")}}
            for k in sec(konusmalar, a.adet)]
    kalip = (Path(__file__).parent / "label.html").read_text(encoding="utf-8")
    gomulu = json.dumps(veri, ensure_ascii=False).replace("</", "<\\/")
    yol = Path("sonuclar/etiketle.html")
    yol.write_text(kalip.replace("__VERI__", gomulu).replace("__SINAV__", a.sinav),
                   encoding="utf-8", newline="\n")
    print(f"{len(veri)} konuşma: {yol.resolve()}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
