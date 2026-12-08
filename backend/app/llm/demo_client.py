import json
import re
import time

from app.llm.client import LLMResponse

SYSTEM_KEYWORDS = (
    "api", "veritaban", "uygulama", "sunucu", "arayüz", "servis", "web", "mobil",
    "backend", "frontend", "kullanıcı", "giriş", "database", "sistem",
)
MIN_DESCRIPTION_LENGTH = 60

DEMO_SYSTEM = {
    "components": [
        {"id": "C-01", "name": "Kullanıcı", "type": "actor", "description": "Uygulamayı tarayıcıdan kullanan kayıtlı kişi"},
        {"id": "C-02", "name": "React Arayüz", "type": "frontend", "description": "Tarayıcıda çalışan tek sayfa uygulaması, JWT'yi saklar"},
        {"id": "C-03", "name": "Node.js API", "type": "api", "description": "Giriş, profil görüntüleme, güncelleme ve fotoğraf yükleme uçları"},
        {"id": "C-04", "name": "PostgreSQL", "type": "database", "description": "Kullanıcı hesapları ve profil bilgileri"},
        {"id": "C-05", "name": "Fotoğraf klasörü", "type": "file_storage", "description": "Sunucudaki profil fotoğrafı klasörü"},
    ],
    "data_flows": [
        {"id": "F-01", "source": "C-01", "target": "C-02", "data": "e-posta, parola ve profil bilgileri", "protocol": None},
        {"id": "F-02", "source": "C-02", "target": "C-03", "data": "giriş isteği, JWT ile profil istekleri, fotoğraf dosyası", "protocol": "HTTPS"},
        {"id": "F-03", "source": "C-03", "target": "C-04", "data": "kullanıcı ve profil sorguları", "protocol": "SQL"},
        {"id": "F-04", "source": "C-03", "target": "C-05", "data": "yüklenen profil fotoğrafları", "protocol": "dosya sistemi"},
    ],
    "trust_boundaries": [
        {"name": "tarayıcı | sunucu", "component_ids": ["C-02", "C-03"]},
        {"name": "uygulama | veri katmanı", "component_ids": ["C-03", "C-04", "C-05"]},
    ],
    "authentication": "E-posta ve parola ile giriş, sunucunun ürettiği JWT",
}


def _threat(component_id, stride, title, description, cwe, likelihood, impact):
    return {
        "component_id": component_id,
        "stride": stride,
        "title": title,
        "description": description,
        "cwe_ids": cwe,
        "likelihood": likelihood,
        "impact": impact,
    }


DEMO_THREATS = [
    _threat("C-02", ["T", "I"], "Profil alanlarında depolanmış XSS",
            "Kullanıcının profil adına yazdığı içerik arayüzde kaçışlanmadan gösterilirse, profili görüntüleyen diğer kullanıcıların tarayıcısında betik çalışabilir.",
            ["CWE-79"], "medium", "high"),
    _threat("C-02", ["S", "E"], "JWT'nin tarayıcı depolamasından çalınması",
            "Token yerel depolamada tutulduğu için arayüzde çalışan kötü amaçlı bir betik token'ı okuyup kullanıcının yerine istek gönderebilir.",
            ["CWE-922"], "medium", "high"),
    _threat("C-03", ["I", "E"], "Başkasının profiline erişim (IDOR)",
            "Profil ucu istekteki kullanıcı kimliğine güvenip kaydın sahibini kontrol etmezse, oturum açmış bir kullanıcı başka kullanıcıların profilini okuyabilir veya değiştirebilir.",
            ["CWE-639"], "high", "high"),
    _threat("C-03", ["S"], "Girişte kaba kuvvet ve parola deneme",
            "Giriş ucunda deneme sınırı yoksa saldırgan sızdırılmış parola listeleriyle hesaplara erişmeyi deneyebilir.",
            ["CWE-307"], "high", "medium"),
    _threat("C-03", ["S", "E"], "JWT imza doğrulamasının zayıf olması",
            "API token imzasını ve algoritmasını sıkı doğrulamazsa değiştirilmiş veya imzasız token ile başka bir kullanıcı gibi davranılabilir.",
            ["CWE-347"], "low", "high"),
    _threat("C-03", ["T", "E"], "Profil güncellemede toplu atama ile rol değiştirme",
            "Profil güncelleme ucu gövdedeki tüm alanları modele yazarsa kullanıcı rol gibi korunması gereken alanları değiştirebilir.",
            ["CWE-915"], "medium", "high"),
    _threat("C-03", ["R"], "Güvenlik olaylarının kayıt altına alınmaması",
            "Başarısız girişler, profil değişiklikleri ve yetki hataları kaydedilmezse kötüye kullanım sonradan tespit edilemez ve kullanıcı yaptığı işlemi inkâr edebilir.",
            ["CWE-778"], "medium", "medium"),
    _threat("C-03", ["D"], "Hız sınırı olmayan uçlarla hizmetin yavaşlatılması",
            "Giriş ve fotoğraf yükleme uçlarına çok sayıda istek gönderilerek sunucu kaynakları tüketilebilir.",
            ["CWE-770"], "medium", "medium"),
    _threat("C-03", ["I"], "Hata mesajlarında iç bilgi ifşası",
            "Ayrıntılı hata mesajları veritabanı yapısı, dosya yolları veya kütüphane sürümleri gibi iç bilgileri istemciye gösterebilir.",
            ["CWE-209"], "medium", "low"),
    _threat("C-04", ["T", "I"], "SQL injection ile veri okunması veya değiştirilmesi",
            "API sorguları kullanıcı girdisini parametresiz birleştirirse saldırgan veritabanındaki kayıtları okuyabilir veya değiştirebilir.",
            ["CWE-89"], "low", "high"),
    _threat("C-04", ["I"], "Parolaların zayıf özetle saklanması",
            "Parolalar yavaş ve tuzlu bir algoritma yerine hızlı bir özetle saklanırsa veritabanı sızıntısında parolalar kolayca kırılabilir.",
            ["CWE-916"], "low", "high"),
    _threat("C-04", ["R"], "Veritabanı değişikliklerinin denetim kaydının olmaması",
            "Profil kayıtlarındaki değişikliklerin kim tarafından ve ne zaman yapıldığı tutulmazsa yetkisiz değişiklikler izlenemez.",
            ["CWE-778"], "low", "medium"),
    _threat("C-04", ["D"], "Ağır sorgularla bağlantı havuzunun tükenmesi",
            "Sınırsız sayfalama veya arama sorguları veritabanı bağlantılarını uzun süre meşgul ederek diğer kullanıcıların isteklerini engelleyebilir.",
            ["CWE-400"], "low", "medium"),
    _threat("C-05", ["T", "D"], "Fotoğraf yüklemede tür ve boyut kontrolünün eksik olması",
            "Yüklenen dosyanın türü ve boyutu sunucuda doğrulanmazsa çalıştırılabilir dosyalar veya çok büyük dosyalar klasöre yazılabilir.",
            ["CWE-434", "CWE-400"], "medium", "high"),
    _threat("C-05", ["I"], "Fotoğraflara doğrudan ve yetkisiz erişim",
            "Klasör tahmin edilebilir yollarla doğrudan sunulursa gizli kalması gereken fotoğraflara oturum açmadan erişilebilir.",
            ["CWE-552"], "medium", "low"),
    _threat("C-05", ["R"], "Dosya işlemlerinin kaydedilmemesi",
            "Fotoğraf yükleme, değiştirme ve silme işlemleri kaydedilmezse kötü amaçlı dosyanın kim tarafından yüklendiği bulunamaz.",
            ["CWE-778"], "low", "medium"),
]

DEMO_NOT_APPLICABLE = [
    {"component_id": "C-01", "stride": "S", "reason": "Kullanıcının kimliğine bürünme tehditleri giriş ucunda (C-03) ele alındı."},
    {"component_id": "C-01", "stride": "R", "reason": "İnkâr riski API kayıtları (C-03) üzerinden ele alındı."},
]

DEMO_REQUIREMENTS = [
    ("Kullanıcı tarafından girilen tüm profil alanları arayüzde bağlama uygun şekilde kaçışlanarak gösterilmelidir.", None),
    ("Oturum token'ı JavaScript ile okunamayan bir konumda saklanmalı ve kısa ömürlü olmalıdır.", None),
    ("Her profil isteğinde kaydın sahibinin token'daki kullanıcıyla aynı olduğu sunucuda kontrol edilmelidir.", "8.2.2"),
    ("Giriş ucunda hesap ve IP başına başarısız deneme sayısı sınırlandırılmalıdır.", "6.3.1"),
    ("API yalnızca beklenen imza algoritmasıyla imzalanmış ve süresi dolmamış JWT'leri kabul etmelidir.", None),
    ("Profil güncelleme ucu yalnızca izin verilen alanları değiştirmeli, rol gibi alanları yok saymalıdır.", None),
    ("Başarısız girişler, yetki hataları ve profil değişiklikleri kullanıcı kimliği ve zaman bilgisiyle kaydedilmelidir.", None),
    ("Giriş ve yükleme uçlarında kullanıcı başına istek hızı sınırlandırılmalıdır.", None),
    ("İstemciye dönen hata mesajları genel olmalı, ayrıntılar yalnızca sunucu kayıtlarında tutulmalıdır.", None),
    ("Tüm veritabanı sorguları parametreli sorgu veya ORM ile oluşturulmalıdır.", None),
    ("Parolalar tuzlu ve yavaş bir parola özetleme algoritmasıyla saklanmalıdır.", None),
    ("Profil kayıtlarındaki değişiklikler değiştiren kullanıcı ve zaman bilgisiyle denetim kaydına yazılmalıdır.", None),
    ("Listeleme ve arama sorgularında sayfa boyutu ve sorgu süresi sınırlandırılmalıdır.", None),
    ("Yüklenen dosyaların türü içerikten doğrulanmalı ve dosya boyutu sınırlandırılmalıdır.", None),
    ("Profil fotoğrafları tahmin edilemeyen adlarla saklanmalı ve erişim yetkisi kontrol edilerek sunulmalıdır.", None),
    ("Dosya yükleme, değiştirme ve silme işlemleri kullanıcı kimliğiyle kaydedilmelidir.", None),
]

DEMO_TESTS = [
    ("Profil adındaki betik çalışmaz", ["Test kullanıcısı oturum açmış"], ["Profil adına HTML etiketi içeren bir metin kaydedilir", "Profil başka bir kullanıcıyla görüntülenir"], ["Metin düz yazı olarak gösterilir", "Tarayıcıda betik çalışmaz"]),
    ("Token betik ile okunamaz", ["Kullanıcı oturum açmış"], ["Tarayıcı geliştirici konsolundan depolama alanları incelenir"], ["Oturum token'ı JavaScript ile erişilebilen alanlarda bulunmaz"]),
    ("Başka kullanıcının profili okunamaz", ["A ve B kullanıcıları kayıtlı", "A oturum açmış"], ["A, B'nin profil kimliğiyle profil isteği gönderir"], ["Sunucu 403 veya 404 döner", "Cevapta B'nin verisi yer almaz"]),
    ("Tekrarlanan başarısız girişler sınırlanır", ["Test hesabı mevcut"], ["Kısa sürede art arda yanlış parolayla giriş denenir"], ["Belirlenen eşikten sonra istekler reddedilir veya geciktirilir", "Olay kaydedilir"]),
    ("Değiştirilmiş token reddedilir", ["Geçerli bir JWT alınmış"], ["Token'ın içeriği değiştirilip imzası güncellenmeden istek gönderilir", "İmza algoritması 'none' olarak işaretlenmiş bir token gönderilir"], ["Her iki istek de 401 ile reddedilir"]),
    ("Profil güncellemeyle rol değiştirilemez", ["Normal kullanıcı oturum açmış"], ["Profil güncelleme isteğine rol alanı eklenir"], ["Kullanıcının rolü değişmez", "İstek yalnızca izin verilen alanları günceller"]),
    ("Güvenlik olayları kaydedilir", ["Kayıt sistemi etkin"], ["Başarısız bir giriş yapılır", "Yetkisiz bir profil isteği gönderilir"], ["Her iki olay kullanıcı kimliği, zaman ve sonuçla kayıtlarda görünür"]),
    ("Yoğun istekler sınırlanır", ["Hız sınırı yapılandırılmış"], ["Bir kullanıcı adına kısa sürede çok sayıda istek gönderilir"], ["Sınır aşıldığında 429 döner", "Diğer kullanıcıların istekleri etkilenmez"]),
    ("Hata mesajı iç bilgi içermez", ["Uygulama üretim ayarlarıyla çalışıyor"], ["Geçersiz biçimde bir istek gönderilir"], ["Cevap genel bir hata mesajı içerir", "Yığın izi, sorgu veya dosya yolu gösterilmez"]),
    ("Sorgu girdisi SQL olarak yorumlanmaz", ["Test veritabanı hazır"], ["Arama ve profil alanlarına SQL özel karakterleri içeren metinler gönderilir"], ["Metinler veri olarak işlenir", "Sorgu hatası veya fazladan kayıt dönmez"]),
    ("Parolalar güçlü özetle saklanır", ["Test hesabı oluşturulmuş"], ["Veritabanındaki parola alanı incelenir"], ["Parola açık metin veya hızlı özet olarak değil, tuzlu yavaş özet olarak saklanır"]),
    ("Profil değişikliği denetim kaydına yazılır", ["Kullanıcı oturum açmış"], ["Kullanıcı profil bilgisini günceller"], ["Denetim kaydında değişikliği yapan kullanıcı, zaman ve değişen alan bulunur"]),
    ("Büyük sorgular sınırlanır", ["Veritabanında çok sayıda kayıt var"], ["Çok büyük sayfa boyutuyla listeleme isteği gönderilir"], ["Sunucu en fazla izin verilen sayıda kayıt döner", "Sorgu belirlenen sürede tamamlanır"]),
    ("Uygunsuz dosya yüklenemez", ["Kullanıcı oturum açmış"], ["Uzantısı resim olan ama içeriği resim olmayan bir dosya yüklenir", "Sınırdan büyük bir resim yüklenir"], ["Her iki yükleme de reddedilir", "Dosya klasöre yazılmaz"]),
    ("Fotoğraflara yetkisiz erişilemez", ["Bir kullanıcının profil fotoğrafı yüklü"], ["Oturum açmadan fotoğrafın adresine istek gönderilir"], ["Erişim reddedilir veya dosya adı tahmin edilemez"]),
    ("Dosya işlemleri kaydedilir", ["Kullanıcı oturum açmış"], ["Kullanıcı fotoğraf yükler ve ardından siler"], ["Her iki işlem kullanıcı kimliği ve zamanla kayıtlarda görünür"]),
]


def _description_from(prompt: str) -> str:
    match = re.search(r'"""\n(.*?)\n"""', prompt, re.DOTALL)
    return match.group(1) if match else ""


def _extraction(prompt: str) -> dict:
    description = _description_from(prompt)
    lowered = description.lower()
    if not any(word in lowered for word in SYSTEM_KEYWORDS):
        return {"status": "off_topic", "questions": [], "system": None}
    if len(description) < MIN_DESCRIPTION_LENGTH:
        return {
            "status": "needs_info",
            "questions": [
                "Sistem hangi bileşenlerden oluşuyor (arayüz, API, veritabanı, dış servisler)?",
                "Kullanıcılar sisteme nasıl giriş yapıyor?",
                "Hangi veriler nerede saklanıyor?",
            ],
            "system": None,
        }
    return {"status": "ok", "questions": [], "system": DEMO_SYSTEM}


def _requirements() -> dict:
    return {
        "requirements": [
            {"threat_id": f"T-{index:02d}", "asvs_id": asvs, "text": text}
            for index, (text, asvs) in enumerate(DEMO_REQUIREMENTS, start=1)
        ]
    }


def _tests() -> dict:
    cases = []
    for index, (title, given, when, then) in enumerate(DEMO_TESTS, start=1):
        cases.append(
            {
                "requirement_id": f"G-{index:02d}",
                "title": title,
                "objective": DEMO_REQUIREMENTS[index - 1][0],
                "given": given,
                "when": when,
                "then": then,
                "risk_checked": DEMO_THREATS[index - 1]["title"],
            }
        )
    return {"test_cases": cases}


class DemoClient:
    model = "demo"

    def __init__(self, delay_seconds: float = 0.4):
        self.delay_seconds = delay_seconds

    def complete(self, system: str, messages: list[dict]) -> LLMResponse:
        time.sleep(self.delay_seconds)
        prompt = messages[0]["content"]
        if prompt.startswith("Aşağıdaki yazılım sistemi tanımını"):
            payload = _extraction(prompt)
        elif prompt.startswith("Aşağıdaki sistem modeli için"):
            payload = {"threats": DEMO_THREATS, "not_applicable": DEMO_NOT_APPLICABLE}
        elif prompt.startswith("Daha önce bu sistem için"):
            payload = {"threats": [], "not_applicable": []}
        elif prompt.startswith("Aşağıdaki tehditlerin"):
            payload = _requirements()
        else:
            payload = _tests()
        return LLMResponse(text=json.dumps(payload, ensure_ascii=False))
