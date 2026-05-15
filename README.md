# AI-Native L3 Micro-Payment Simulation

Bu proje, yapay zeka ajanları arasında Layer 3 (L3) state channel tabanlı mikro-ödeme ekonomisini simüle eder. Amaç, binlerce off-chain işlemi tek bir Layer 2 (L2) final uzlaşması ile bağlayarak maliyetleri ve gaz kullanımını minimize etmektir.

## Ne yapar?
- `DataBuyerAI` ve `DataSellerAI` ajanları ile alıcı-satıcı senaryosu kurar
- Her kanal için off-chain mikro-ödeme işlemlerini yönetir
- Son durumda sadece bir L2 uzlaşma işlemi oluşturarak gaz maliyetini düşürür
- Çoklu ajanlı senaryolar ve stres testi senaryolarını destekler

## Proje yapısı
- `simulation.py` : Ana simülasyon programı
- `agents/` : AI ajanları ve ödeme kanalı mantığı
- `blockchain/` : Mock L2 rollup simülasyonu
- `core/` : Kriptografi ve state channel temel bileşenleri
- `requirements.txt` : Proje bağımlılık notları
- `l2_ledger.json` : Simülasyon sonrası L2 uzlaşma kayıtları için örnek defter

## Gereksinimler
- Python 3.10+ önerilir
- Proje yalnızca Python standart kütüphanelerini kullanır

## Nasıl çalıştırılır
```bash
python simulation.py
```

## Neden önemli?
Bu simülasyon, veri tüketimi ve veri satışı yapan AI ekonomilerinde maliyet verimliliğini göstermeyi hedefler. Gerçek dünyada 1000 off-chain mikro işlem için yalnızca 1 blockchain uzlaşma işlemi gerektiren bir model öne çıkar.

## Notlar
- Repo `main` dalında ve `origin` olarak GitHub'da `https://github.com/themaden/a--m-cropayment.git` adresine bağlıdır.
- `README.md` dosyası proje tanımı ve kullanım bilgisi içerir.

