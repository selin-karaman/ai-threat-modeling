# Bilgi tabanı

Bu klasör, modelin ürettiği referansları doğrulamak için kullanılan resmî listeleri içerir:

| Dosya | Kaynak | Lisans |
|---|---|---|
| `cwe.csv` | MITRE CWE, Research Concepts görünümü (CWE-1000): https://cwe.mitre.org/data/csv/1000.csv.zip | CWE Terms of Use |
| `asvs.csv` | OWASP ASVS 5.0.0 İngilizce CSV: https://github.com/OWASP/ASVS | CC BY-SA 4.0 |

Dosyaları indirmek veya güncellemek için:

```bash
docker compose run --rm backend python scripts/fetch_knowledge_base.py
```

Modelin yazdığı bir CWE veya ASVS numarası bu listelerde yoksa sonuçlara kaydedilmez ve doğrulama raporunda gösterilir.
