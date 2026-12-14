"""Az sayıda konuşmadan çıkan oranların ne kadar güvenilir olduğunu gösterir."""
from math import comb, sqrt


def wilson(basari, toplam, z=1.96):
    """Oranın %95 güven aralığı. 0/24 gibi uç sonuçlarda da anlamlı kalır."""
    if not toplam:
        return 0.0, 1.0
    p = basari / toplam
    orta = p + z * z / (2 * toplam)
    pay = z * sqrt(p * (1 - p) / toplam + z * z / (4 * toplam**2))
    bolu = 1 + z * z / toplam
    return max(0.0, (orta - pay) / bolu), min(1.0, (orta + pay) / bolu)


def eslesmis_fark(a, b):
    """Aynı sorulardaki iki sürüm: (düzelen, bozulan, p değeri). Kesin McNemar testi.

    p küçükse fark şansla zor açıklanır. a ve b: {soru kimliği: geçti mi}
    """
    ortak = a.keys() & b.keys()
    duzelen = sum(not a[i] and b[i] for i in ortak)
    bozulan = sum(a[i] and not b[i] for i in ortak)
    n, k = duzelen + bozulan, min(duzelen, bozulan)
    p = min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n) if n else 1.0
    return duzelen, bozulan, p
