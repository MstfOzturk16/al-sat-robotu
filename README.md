# Algoritmik Kripto Al-Sat Botu 🤖📈

Bu proje, kripto para piyasalarında (özellikle Binance Vadeli İşlemler / Futures) belirlenen stratejilere göre otomatik alım-satım işlemleri gerçekleştiren, Python tabanlı bir ticaret botudur.

## 🚀 Özellikler

* **Otomatik İşlem:** Belirlenen algoritmalara göre piyasayı izler ve otonom olarak işlem açıp kapatır.
* **Gelişmiş Backtest:** `vectorbt` kütüphanesi kullanılarak geçmiş veriler üzerinde strateji performans analizi yapılabilir.
* **Hızlı API Bağlantısı:** `ccxt` kütüphanesi ile borsa arasında güvenilir ve hızlı veri alışverişi sağlanır.
* **Güvenli Yapı:** API ve gizli anahtarlar ana koddan bağımsız olarak `config.py` dosyasında tutulur.

## 🛠️ Kullanılan Teknolojiler

* Python 3.x
* **Borsa Entegrasyonu:** `ccxt`
* **Backtest & Veri Analizi:** `vectorbt`, `pandas`, `numpy`

## 💻 Kurulum ve Kullanım


1. Depoyu bilgisayarınıza klonlayın:
```bash
   git clone [https://github.com/MstfOzturk16/al-sat-robotu.git](https://github.com/MstfOzturk16/al-sat-robotu.git)

2. config.py dosyasını açın ve API bilgilerinizi girin:
# Örnek config.py içeriği
   API_KEY = "Sizin_Api_Anahtariniz"
   API_SECRET = "Sizin_Gizli_Anahtariniz"

3.botu başlatın
python bot.py


⚠️ÖNEMLİ UYARI⚠️

-Bu yazılım tamamen eğitim ve araştırma amacıyla geliştirilmiştir. Gerçek bakiye ile işlem yapmadan önce sistemin testnet (deneme) ağlarında detaylıca incelenmesi ve backtest edilmesi şiddetle tavsiye edilir.

