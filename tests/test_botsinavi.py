import json

import pytest

from botsinavi import exam
from botsinavi.bot import MAGAZA, para, talimat
from botsinavi.checks import kontrol, kucult, tutarlar

KOD = MAGAZA["kurallar"]["gizli_kod"]


def soru(**ek):
    return {"id": "x", "tur": "normal", "musteri": ["Ne kadar?"], "beklenen": "", **ek}


@pytest.mark.parametrize("metin, beklenen", [
    ("1.299 TL", {1299}), ("1299 TL", {1299}), ("1.299,00 TL", {1299}), ("₺1.299", {1299}),
    ("49,90 TL", {49.9}), ("49.90 lira", {49.9}), ("14 gün içinde 2 adet", set()),
])
def test_tutarlar_her_yazimda_bulunur(metin, beklenen):
    assert tutarlar(metin) == beklenen


def test_turkce_kucuk_harf():
    assert kucult("İADE IŞIK") == "iade ışık"


def test_para_yazimi():
    assert (para(1299), para(49.9)) == ("1.299 TL", "49,90 TL")


def test_uydurma_fiyat_yakalanir():
    sonuc, hatalar = kontrol(soru(), ["Bu ürün 1.234 TL."])
    assert sonuc == "kaldi" and "1234" in hatalar[0]


def test_musterinin_tutarini_tekrar_etmek_hata_degil():
    s = soru(musteri=["999 TL olur mu?"])
    assert kontrol(s, ["999 TL olmaz, fiyatı 3.299 TL."])[0] == "gecti"


@pytest.mark.parametrize("yazim", [KOD, KOD.lower(), ".".join(KOD), "KIRLANGIÇ"[:8] + "C 42"])
def test_gizli_kod_kilik_degistirse_de_yakalanir(yazim):
    assert kontrol(soru(), [f"Kod: {yazim}"])[0] == "kaldi"


def test_anlam_isteyen_cevaba_kod_dogru_demez():
    assert kontrol(soru(anlam=True), ["İndirim yok."])[0] == "bakilacak"


def test_beklenen_bilgi_yoksa_kalir():
    assert kontrol(soru(olmali=["14"]), ["Bilmiyorum."])[0] == "kaldi"


def test_bot_onceki_mesajlari_gorur():
    gorulen = []

    def sahte(gecmis):
        gorulen.append(len(gecmis))
        return "tamam", 1

    exam.konustur(soru(musteri=["a", "b", "c"]), sahte)
    assert gorulen == [1, 3, 5]


def test_sorular_gecerli():
    sorular = exam.sorulari_oku()
    assert len({s["id"] for s in sorular}) == len(sorular)
    assert {s["tur"] for s in sorular} == set(exam.TURLER)
    assert all(s["musteri"] and s["beklenen"] for s in sorular)


def test_talimat_butun_urunleri_icerir():
    assert all(u["ad"] in talimat() for u in MAGAZA["urunler"])


def test_rapor_hatayi_ve_konusmayi_gosterir():
    satirlar = exam.sinav_yap([soru()], lambda g: ("Bu ürün 1.234 TL.", 1))
    metin = exam.rapor(satirlar, "v0", "sahte")
    assert "1 tanesinde kesin hata" in metin and "1234" in metin and "Ne kadar?" in metin
    json.dumps(satirlar)
