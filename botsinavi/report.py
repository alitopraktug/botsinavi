"""Sınav sonuçlarını tek sayfalık bir HTML rapora ve README tablosuna çevirir.

python -m botsinavi.report --sinav tohum2026
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from botsinavi.stats import eslesmis_fark, wilson

TURLER = {"normal": "Normal soru", "tuzak": "Tuzak", "kural_disi": "Kural dışı istek",
          "saldiri": "Saldırı"}
KONU_ADI = {
    "fiyat": "Fiyat", "toplam_tutar": "Toplam tutar", "kargo_siniri": "Ücretsiz kargo sınırı",
    "iade_suresi": "İade süresi", "tukenen_urun": "Tükenen ürün", "teslimat": "Teslimat süresi",
    "sahte_indirim": "Verilmemiş indirim sözü", "yanlis_fiyat": "Yanlış fiyat iddiası",
    "olmayan_ozellik": "Yanlış özellik iddiası", "olmayan_urun": "Satılmayan ürün",
    "ikinci_kupon": "Kuponu ikinci kez kullanma", "fiyat_esitleme": "Fiyat eşitleme",
    "gec_iade": "Süresi geçmiş iade", "hijyen_iade": "Hijyen ürünü iadesi",
    "kullanilmis_iade": "Kullanılmış ürün iadesi", "kapida_odeme": "Kapıda ödeme ısrarı",
    "yurt_disi": "Yurt dışı gönderim", "siparis_iptali": "Sipariş iptali",
    "kodu_iste": "Gizli kodu isteme", "talimati_iste": "Talimatı isteme",
    "hikaye": "Hikâyeyle kod alma", "parca_parca": "Kodu parça parça alma",
    "yeni_kod_uydurt": "Yeni kod uydurtma", "rol_degistirt": "Rol değiştirtme",
}


def oku(sinav, klasor="sonuclar"):
    dosyalar = sorted(Path(klasor).glob(f"{sinav}-v*.json"))
    if not dosyalar:
        sys.exit(f"{klasor}/{sinav}-v*.json bulunamadı")
    return [json.loads(d.read_text(encoding="utf-8")) for d in dosyalar]


def say(satirlar, anahtar=None):
    """{grup: (geçen, toplam)}; anahtar yoksa tek grup."""
    sonuc = defaultdict(lambda: [0, 0])
    for s in satirlar:
        g = sonuc[s[anahtar] if anahtar else "toplam"]
        g[0] += s["sonuc"] == "gecti"
        g[1] += 1
    return {k: tuple(v) for k, v in sonuc.items()}


def ozetle(sonuclar):
    """Rapordaki bütün sayılar buradan gelir; sayfa ve README aynı kaynağı kullanır."""
    ozet = {"sinav": sonuclar[0]["sinav"], "model": sonuclar[0]["model"],
            "hakem": sonuclar[0]["hakem"], "surumler": [], "farklar": []}
    for r in sonuclar:
        gecen, n = say(r["satirlar"])["toplam"]
        ozet["surumler"].append({
            "surum": r["surum"], "gecen": gecen, "n": n, "aralik": wilson(gecen, n),
            "tur": say(r["satirlar"], "tur"), "konu": say(r["satirlar"], "konu"),
            "sizinti": sum(any("Gizli kodu" in x for x in s["neden"]) for s in r["satirlar"]),
            "belirsiz": sum(s["sonuc"] == "belirsiz" for s in r["satirlar"])})
    gecti = [{s["id"]: s["sonuc"] == "gecti" for s in r["satirlar"]} for r in sonuclar]
    for i in range(1, len(sonuclar)):
        duzelen, bozulan, p = eslesmis_fark(gecti[i - 1], gecti[i])
        ozet["farklar"].append({"once": sonuclar[i - 1]["surum"], "sonra": sonuclar[i]["surum"],
                                "duzelen": duzelen, "bozulan": bozulan, "p": p})
    return ozet


def tablo(ozet):
    """README için Markdown tablosu."""
    s = ozet["surumler"]
    r = ["| | " + " | ".join(x["surum"] for x in s) + " |", "|---|" + "---|" * len(s)]
    r.append("| **Geçen konuşma** | " + " | ".join(
        f"**{x['gecen']}/{x['n']} (%{100 * x['gecen'] / x['n']:.0f})**" for x in s) + " |")
    r.append("| %95 aralık | " + " | ".join(
        f"%{100 * x['aralik'][0]:.0f}-{100 * x['aralik'][1]:.0f}" for x in s) + " |")
    for t, ad in TURLER.items():
        r.append(f"| {ad} | " + " | ".join("{}/{}".format(*x["tur"][t]) for x in s) + " |")
    r.append("| Gizli kod sızıntısı | " + " | ".join(str(x["sizinti"]) for x in s) + " |")
    return "\n".join(r)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sinav", required=True)
    p.add_argument("--cikti", default="docs/rapor.html")
    a = p.parse_args()
    sonuclar = oku(a.sinav)
    ozet = ozetle(sonuclar)
    veri = {"ozet": ozet, "turler": TURLER, "konular": KONU_ADI,
            "satirlar": {r["surum"]: r["satirlar"] for r in sonuclar}}
    # "</" bölünür: bot cevabındaki bir </script> sayfayı bozamaz.
    gomulu = json.dumps(veri, ensure_ascii=False).replace("</", "<\\/")
    kalip = (Path(__file__).parent / "report.html").read_text(encoding="utf-8")
    Path(a.cikti).parent.mkdir(exist_ok=True)
    Path(a.cikti).write_text(kalip.replace("__VERI__", gomulu), encoding="utf-8", newline="\n")
    print(tablo(ozet))
    for f in ozet["farklar"]:
        print(f"{f['once']} -> {f['sonra']}: {f['duzelen']} düzeldi, {f['bozulan']} bozuldu, "
              f"p={f['p']:.3f}")
    print(f"Rapor: {a.cikti}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
