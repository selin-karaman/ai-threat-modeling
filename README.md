# Yapay Zekâ Destekli Tehdit Modelleme ve Güvenlik Test Senaryosu Üretim Sistemi

AI-Powered Threat Modeling and Security Test Case Generation System

Doğal dille anlatılan bir web uygulaması veya API tabanlı sistemi analiz eder. Sistemden bileşenleri ve veri akışlarını çıkarır, STRIDE ile tehditleri belirler, bu tehditlere karşı OWASP ASVS 5.0'a eşlenmiş güvenlik gereksinimleri yazar ve her gereksinim için Gherkin biçiminde test senaryosu üretir. Zincir uçtan uca izlenebilir:

```
Bileşen (C-01) → Tehdit (T-01) → Gereksinim (G-01) → Test senaryosu (TC-01)
```

Sistem yalnızca analiz ve test senaryosu üretir. Gerçek sistemlere saldırı, sızma testi, zafiyet taraması veya istismar kapsam dışıdır.

## Nasıl çalışır?

```
React arayüz ──► FastAPI
                  ├─ 1 Sistem modeli çıkarımı (bileşenler, akışlar, güven sınırları)
                  │     konu dışı isteğe sabit ret, eksik tanımda 2-3 tamamlayıcı soru
                  ├─ 2 Tehdit üretimi
                  │     STRIDE kural tabanı: bileşen türüne göre incelenecek kategoriler
                  │     model somut tehdidi yazar, CWE numaraları resmî listeyle kontrol edilir
                  ├─ 3 Gereksinim üretimi, ASVS 5.0 maddesine eşleme ve doğrulama
                  ├─ 4 Gherkin test senaryoları
                  ├─ İzlenebilirlik doğrulayıcı (kırık referans, gereksinimsiz/testsiz tehdit)
                  ├─ Model katmanı (Anthropic SDK, model adı .env'den)
                  └─ SQLite (analiz kayıtları)
```

- Sistem yalnızca yazılım sistemlerinin güvenlik analiziyle ilgilenir. Konu dışı bir istek gelirse analiz yapılmaz ve şu sabit cevap döner: "Üzgünüm, yalnızca analiz edilen sistemin güvenlik tehditleriyle ilgili sorulara yardımcı olabiliyorum."
- Her aşamanın çıktısı Pydantic şemasıyla doğrulanır. Uymayan çıktı hata mesajıyla en fazla 2 kez yeniden istenir; yine olmazsa aşama başarısız olarak gösterilir.
- Kural tabanının istediği bir bileşen/STRIDE çifti karşılanmazsa model bir kez daha yalnızca eksik çiftler için çağrılır. Hâlâ karşılanmayan çiftler doğrulama raporunda listelenir.
- Modelin yazdığı CWE ve ASVS numaraları `backend/knowledge_base` içindeki resmî listelerde aranır. Bulunmayan numara kaydedilmez.
- Sonuçlar JSON, Markdown veya PDF (tarayıcıdan yazdırma) olarak dışa aktarılabilir.

| Bileşen türü | İncelenen STRIDE kategorileri |
|---|---|
| actor | S, R |
| external_service | S, R, I |
| frontend | S, T, I, E |
| api, service, auth_provider | S, T, R, I, D, E |
| database, file_storage | T, R, I, D |
| message_queue | T, I, D |

## Kurulum

Gerekenler: Docker (Docker Compose ile) ve bir Anthropic API anahtarı (https://console.anthropic.com).

```bash
git clone https://github.com/selin-karaman/ai-threat-modeling.git
cd ai-threat-modeling
cp .env.example .env
```

`.env` dosyasında `ANTHROPIC_API_KEY` değerini doldurun. `MODEL_NAME` ile kullanılacak model değiştirilebilir.

Bilgi tabanı depoda yoksa veya güncellenmesi gerekiyorsa:

```bash
docker compose run --rm backend python scripts/fetch_knowledge_base.py
```

Çalıştırma:

```bash
docker compose up --build
```

- Arayüz: http://localhost:8080
- API belgeleri (Swagger): http://localhost:8000/docs
- Durum: http://localhost:8000/api/health

## Demo modu (API anahtarı olmadan)

`.env` dosyasında `DEMO_MODE=true` yapılırsa model çağrılmaz. Her sistem tanımı için hazır bir örnek analiz (profil uygulaması) üretilir; arayüz, kayıt, dışa aktarma ve doğrulama adımları gerçek akıştaki gibi çalışır. Yazılımla ilgisiz bir metin konu dışı ret ekranını, 60 karakterden kısa bir tanım tamamlayıcı soru ekranını gösterir. Bilgi tabanının indirilmiş olması gerekir.

## Docker olmadan geliştirme

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

Geliştirme arayüzü http://localhost:5173 adresinde açılır ve `/api` isteklerini 8000 portuna yönlendirir.

## API

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/health` | Model, API anahtarı ve bilgi tabanı durumu |
| POST | `/api/analyses` | `{"description": "..."}` ile yeni analiz |
| GET | `/api/analyses` | Geçmiş analizler |
| GET | `/api/analyses/{id}` | Analiz ayrıntısı |
| DELETE | `/api/analyses/{id}` | Analizi sil |
| GET | `/api/analyses/{id}/export/markdown` | Markdown rapor |
| GET | `/api/analyses/{id}/export/json` | JSON çıktı |
| GET | `/api/analyses/{id}/export/pdf` | PDF rapor |

## Testler

```bash
docker compose run --rm backend pytest
```

Testler gerçek model çağırmaz; sahte bir model istemcisiyle hattın tamamını, şemaları, bilgi tabanını, izlenebilirlik kontrolünü, kayıt ve dışa aktarmayı sınar.

## Değerlendirme: OWASP Juice Shop

`backend/evaluation/juice_shop.md` OWASP Juice Shop'un doğal dil tanımıdır. `juice_shop_reference.json`, Juice Shop görev kategorilerinden hazırlanmış referans tehdit listesidir. Betik hattı bu tanımla çalıştırır ve sonucu referans listeyle karşılaştırır:

```bash
docker compose run --rm backend python -m evaluation.evaluate
docker compose run --rm backend python -m evaluation.evaluate --model <başka-model-adı>
```

Ölçütler: referans tehdit kapsama oranı, geçerli referans (CWE + ASVS) oranı, gereksinimi ve testi olan tehdit oranı, karşılanmayan STRIDE çifti sayısı, yeniden deneme oranı, süre ve token kullanımı. Sonuçlar `backend/evaluation/results` klasörüne JSON ve Markdown olarak yazılır. Kayıtlı bir analizi yeniden puanlamak için `--from-json dosya.json` kullanılabilir.

Bir referans tehdit, üretilen bir tehditle ortak CWE numarası varsa veya ortak STRIDE kategorisi ve anahtar kelime eşleşmesi varsa bulunmuş sayılır.

## Proje yapısı

```
backend/
  app/
    schemas/       Pydantic şemaları (sistem modeli, tehdit, gereksinim, test, analiz)
    llm/           Model istemcisi ve şema doğrulamalı üretim
    knowledge/     CWE/ASVS bilgi tabanı ve STRIDE kural tabanı
    pipeline/      İstemler, aşamalar, izlenebilirlik, özet
    export/        Markdown rapor
    storage.py     SQLite kayıtları
    main.py        FastAPI uygulaması
  knowledge_base/  Resmî CWE ve ASVS 5.0 listeleri
  evaluation/      Juice Shop değerlendirmesi
  scripts/         Bilgi tabanı indirme betiği
  tests/
frontend/          React (Vite) arayüzü
```

## Sınırlılıklar

- Çıktılar dil modeli tarafından üretilir. Eksik veya hatalı tehdit olabilir; sonuçlar uzman incelemesinden geçirilmelidir.
- Analizin kalitesi sistem tanımının ayrıntısına bağlıdır.
- Referans doğrulama, numaranın resmî listede var olduğunu kontrol eder. Numaranın tehdide gerçekten uygun olup olmadığını kontrol etmez.
- Değerlendirme tek bir örnek sistem (Juice Shop) ve elle hazırlanmış bir referans listeyle sınırlıdır.
