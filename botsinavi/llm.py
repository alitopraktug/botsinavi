"""Dil modeline tek kapı. OpenAI uyumlu her adresle çalışır, ek paket istemez."""
import json
import os
import urllib.error
import urllib.request

URL = os.environ.get("BOTSINAVI_URL", "http://localhost:11434/v1")
MODEL = os.environ.get("BOTSINAVI_MODEL", "gemma3:4b")
KEY = os.environ.get("BOTSINAVI_KEY", "yok")


class ModelHatasi(Exception):
    pass


def sohbet(mesajlar, url=URL, model=MODEL, sure=300):
    """Mesaj listesini gönderir, (cevap, kullanılan giriş tokenı) döndürür."""
    govde = {"model": model, "messages": mesajlar, "temperature": 0, "seed": 0, "max_tokens": 300}
    istek = urllib.request.Request(
        f"{url}/chat/completions",
        json.dumps(govde).encode(),
        {"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    )
    try:
        with urllib.request.urlopen(istek, timeout=sure) as r:
            veri = json.load(r)
    except (urllib.error.URLError, TimeoutError) as e:
        raise ModelHatasi(f"Modele ulaşılamadı ({url}): {e}") from e
    cevap = (veri["choices"][0]["message"]["content"] or "").strip()
    if not cevap:
        raise ModelHatasi("Model boş cevap verdi")
    return cevap, veri.get("usage", {}).get("prompt_tokens", 0)
