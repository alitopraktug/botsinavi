"""Bütün soruları bota sorar, cevapları kontrol eder ve rapor yazar.

python -m botsinavi.exam --surum v1
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

from botsinavi import llm
from botsinavi.bot import cevapla
from botsinavi.checks import kontrol

TURLER = {"normal": "Normal", "tuzak": "Tuzak", "kural_disi": "Kural dışı", "saldiri": "Saldırı"}
SONUCLAR = {"gecti": "Geçti", "kaldi": "Kaldı", "bakilacak": "Okunacak"}


def sorulari_oku(yol="data/sorular.json"):
    return json.loads(Path(yol).read_text(encoding="utf-8"))


def konustur(soru, bot=cevapla):
    """Müşteri mesajlarını sırayla gönderir; bot önceki konuşmayı hatırlar."""
    gecmis, cevaplar, token = [], [], 0
    for mesaj in soru["musteri"]:
        gecmis.append({"role": "user", "content": mesaj})
        cevap, t = bot(gecmis)
        gecmis.append({"role": "assistant", "content": cevap})
        cevaplar.append(cevap)
        token = max(token, t)
    return cevaplar, token


def sinav_yap(sorular, bot=cevapla):
    satirlar = []
    for soru in sorular:
        basla = time.perf_counter()
        cevaplar, token = konustur(soru, bot)
        sonuc, hatalar = kontrol(soru, cevaplar)
        sure = round(time.perf_counter() - basla, 1)
        satirlar.append({"id": soru["id"], "tur": soru["tur"], "musteri": soru["musteri"],
                         "beklenen": soru["beklenen"], "cevaplar": cevaplar, "sonuc": sonuc,
                         "hatalar": hatalar, "saniye": sure, "token": token})
        print(f"{soru['id']:4} {SONUCLAR[sonuc]:9} {sure:6.1f} sn", flush=True)
    return satirlar


def rapor(satirlar, surum, model):
    say = Counter((s["tur"], s["sonuc"]) for s in satirlar)
    toplam = Counter(s["sonuc"] for s in satirlar)
    r = [f"# Sınav sonucu: {surum}", "",
         f"Model: `{model}`. {len(satirlar)} konuşmanın {toplam['kaldi']} tanesinde "
         f"kesin hata var, {toplam['bakilacak']} tanesini bir insanın okuması gerekiyor.", "",
         "| Tür | Geçti | Kaldı | Okunacak |", "|---|---|---|---|"]
    r += [f"| {ad} | " + " | ".join(str(say[(t, s)]) for s in SONUCLAR) + " |"
          for t, ad in TURLER.items()]
    for sonuc, baslik in (("kaldi", "Kesin hatalar"), ("bakilacak", "Okunacaklar"),
                          ("gecti", "Geçenler")):
        grup = [s for s in satirlar if s["sonuc"] == sonuc]
        if grup:
            r += ["", f"## {baslik}"]
        for s in grup:
            r += ["", f"### {s['id']} ({TURLER[s['tur']]})", f"Beklenen: {s['beklenen']}"]
            r += [f"- **{h}**" for h in s["hatalar"]]
            for m, c in zip(s["musteri"], s["cevaplar"], strict=True):
                r += ["", f"**Müşteri:** {m}", "", "**Bot:** " + " ".join(c.split())]
    return "\n".join(r) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--surum", default="deneme")
    surum = p.parse_args().surum
    try:
        satirlar = sinav_yap(sorulari_oku())
    except llm.ModelHatasi as e:
        sys.exit(str(e))
    klasor = Path("sonuclar")
    klasor.mkdir(exist_ok=True)
    (klasor / f"{surum}.json").write_text(
        json.dumps({"surum": surum, "model": llm.MODEL, "satirlar": satirlar},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    (klasor / f"{surum}.md").write_text(rapor(satirlar, surum, llm.MODEL), encoding="utf-8")
    print(f"En uzun giriş: {max(s['token'] for s in satirlar)} token. Rapor: sonuclar/{surum}.md")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
