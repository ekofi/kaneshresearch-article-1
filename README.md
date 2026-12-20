# The AI Product Graveyard — Kanesh Research

What happened to the AI products launched in 2024? A pre-registered study using only public data.

- **Plan:** [PREREGISTRATION.md](PREREGISTRATION.md)
- **Collector:** `collect.py` (Python 3.9+, standard library only, no API keys)

## Nasıl çalıştırılır (Türkçe)

Hiçbir kurulum, hesap ya da API anahtarı gerekmiyor. Mac'te Python 3 zaten yüklü.

**1. Örneklemi oluştur (bir kez, ~3 dakika)**

```bash
cd graveyard
python3 collect.py sample
```

Hacker News'teki 2024 "Show HN" gönderilerini ve Y Combinator'ın 2024 şirketlerini indirir. Sonuçlar `data/sample/` klasörüne yazılır. Henüz hiçbir siteye bakılmaz.

**2. Ön-kaydı kilitle: GitHub'a yükle**

Bu klasörü **herkese açık (public)** yeni bir GitHub deposu olarak yükle. `PREREGISTRATION.md` ve `data/sample/` aynı commit'te olmalı. Commit'in tarihi, sonuçları görmeden önce plan yaptığımızın kanıtıdır.

**3. Birinci ölçüm (~10–20 dakika)**

```bash
python3 collect.py check --vantage home
```

Her siteyi bir kez ziyaret eder. Sonuç `data/checks/` klasörüne yazılır.

**4. İkinci nokta (isteğe bağlı ama önerilir)**

GitHub → Actions → "Website check" → **Run workflow**. Aynı kontrolü GitHub'ın sunucularından yapar ve sonucu depoya kaydeder.

**5. En az 7 gün sonra ikinci ölçüm**

3. ve 4. adımları tekrarla. Bir sitenin "ölü" sayılması için iki ölçümde de ölü görünmesi gerekiyor.

**6. Dosyaları bana gönder**

`data/sample/` ve `data/checks/` klasörlerini sıkıştırıp sohbete yükle. Analizi ve makaleyi ben yapacağım.
