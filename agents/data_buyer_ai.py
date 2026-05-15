"""
╔══════════════════════════════════════════════════════════════════════════╗
║                    agents/data_buyer_ai.py                               ║
║              Veri Satın Alan Yapay Zeka Ajanı                            ║
╚══════════════════════════════════════════════════════════════════════════╝

AMAÇ:
  Bu ajan, bir "müşteri AI"dır. Başka AI'lardan veri satın almak için
  sürekli mikro ödeme yapar. Gerçek dünya örneği:
  
    - Finansal Trading Botu → Fiyat verisi satın alır
    - Tıbbi Teşhis AI       → Hasta verisi satın alır
    - Araştırma AI          → Akademik makale erişimi satın alır
    - Otonom Araç AI        → Yol durumu verisi satın alır

DAVRANIŞ:
  1. Bir satıcı (DataSellerAI) ile kanal açar
  2. İstediği veri türlerini belirler (fiyat verisi, haber özeti vb.)
  3. Her veri için küçük bir ödeme yapar (0.0001 - 0.01 token arası)
  4. Aldığı veriyi "işler" (simülasyonda yazdırıyoruz)
  5. Bütçesi bitene ya da işi tamamlanana kadar devam eder
"""

import time
import random
from typing import Optional, List

from agents.base_agent import BaseAgent
from core.state_channel import StateChannel


# ─── Veri İstek Tipleri ───────────────────────────────────────────────────────
# Alıcı AI'ın satın alabileceği farklı veri kategorileri ve fiyatları
DATA_CATALOG = {
    "fiyat_verisi":       {"price": 0.0001, "description": "BTC/ETH anlık fiyat"},
    "haber_ozeti":        {"price": 0.0005, "description": "Kripto haber özeti"},
    "risk_analizi":       {"price": 0.0010, "description": "Portföy risk skoru"},
    "piyasa_trendi":      {"price": 0.0008, "description": "24h piyasa trendi"},
    "wallet_aktivitesi":  {"price": 0.0003, "description": "Büyük cüzdan hareketleri"},
    "duygu_analizi":      {"price": 0.0006, "description": "Sosyal medya sentiment"},
    "onchain_metrik":     {"price": 0.0004, "description": "On-chain aktivite skoru"},
}


class DataBuyerAI(BaseAgent):
    """
    Sürekli veri satın alan, mikro ödeme yapan AI ajan.
    
    Bu ajan aşağıdaki akıllı davranışları sergiler:
    - Bütçesini yönetir (bakiye biterse kanalı kapatır)
    - Farklı veri tiplerini önceliklendirir
    - Başarısız işlemleri kayıt altına alır
    - İtibarını korumak için güvenilir davranır
    """

    def __init__(self, name: str, initial_balance: float = 10.0):
        super().__init__(name, initial_balance)
        self.role = "ALICI AI"  # BaseAgent'taki role değişkeni override edildi

        # ── Alıcıya Özel Özellikler ────────────────────────────────────────
        self.purchased_data: List[dict] = []  # Satın alınan tüm veriler
        self.total_spent    = 0.0             # Toplam harcanan token
        self.channel: Optional[StateChannel] = None  # Aktif kanal referansı

        # Alıcının veri ihtiyaç listesi (rastgele oluşturuluyor)
        self.data_needs = list(DATA_CATALOG.keys())

        print(f"   🛒 Veri İhtiyaçları: {', '.join(self.data_needs[:3])}... ({len(self.data_needs)} tip)")

    def open_channel_with_seller(
        self,
        seller,                      # DataSellerAI nesnesi
        deposit_amount: float = 5.0  # Kanala koyacağı token miktarı
    ) -> Optional[StateChannel]:
        """
        Bir satıcı ajanla State Channel açar.
        
        NEDEN KANAL AÇIYORUZ?
          Diyelim ki 10.000 veri isteği yapacağız.
          Her biri için blockchain işlemi = imkansız (pahalı + yavaş).
          Kanal açarak: 10.000 işlem = bellekte, hızda ve bedavaya!
        
        Args:
            seller:         Satıcı DataSellerAI nesnesi
            deposit_amount: Kanala kilitlenecek token miktarı
        
        Returns:
            StateChannel: Açık kanal, veya None (bakiye yetersiz)
        """
        print(f"\n📣 {self.name} → {seller.name} ile kanal açıyor...")

        # Cüzdanda yeterli bakiye var mı?
        if self.wallet_balance < deposit_amount:
            print(f"   ❌ Yetersiz bakiye! Mevcut: {self.wallet_balance:.4f}, Gereken: {deposit_amount:.4f}")
            return None

        # Cüzdandan miktarı çek (kanala kilitle)
        self.withdraw(deposit_amount)
        seller.withdraw(seller.channel_collateral)  # Satıcı da kendi payını koyar

        # State Channel oluştur ve aç
        channel = StateChannel(
            agent_a_identity  = self.identity,
            agent_b_identity  = seller.identity,
            initial_balance_a = deposit_amount,
            initial_balance_b = seller.channel_collateral,
        )
        channel.open()

        # Referansları kaydet
        self.channel = channel
        self.active_channels.append(channel.channel_id)

        return channel

    def buy_data(
        self,
        channel: StateChannel,
        seller,
        data_type: str = None,
        verbose: bool = True
    ) -> bool:
        """
        Satıcıdan tek bir veri satın alır ve ödeme yapar.
        
        AKIŞ:
          1. Hangi veriyi istediğine karar ver
          2. Fiyatı kontrol et
          3. State Channel üzerinden ödeme gönder (off-chain!)
          4. Satıcının onayını al
          5. Veriyi kaydet
        
        Args:
            channel:   Ödeme yapılacak State Channel
            seller:    Veri sağlayan DataSellerAI
            data_type: İstenilen veri tipi (None ise rastgele seçilir)
            verbose:   Detaylı log gösterilsin mi?
        
        Returns:
            bool: İşlem başarılı mı?
        """
        # ── Veri Tipi Seçimi ───────────────────────────────────────────────
        if data_type is None:
            data_type = random.choice(self.data_needs)

        if data_type not in DATA_CATALOG:
            if verbose:
                print(f"   ❓ Bilinmeyen veri tipi: {data_type}")
            return False

        catalog_item = DATA_CATALOG[data_type]
        price        = catalog_item["price"]
        description  = catalog_item["description"]

        # ── Bakiye Kontrolü (kanal içi) ────────────────────────────────────
        if channel.balance_a < price:
            if verbose:
                print(f"   💸 {self.name}: Kanal bakiyesi yetersiz! ({channel.balance_a:.6f} < {price})")
            return False

        # ── Off-Chain Ödeme Yap! ───────────────────────────────────────────
        # Bu satır, blockchain'e HİÇ GİTMEDEN ödeme yapıyor.
        # Sadece StateChannel.transfer() çağrılıyor.
        tx = channel.transfer(
            sender_identity = self.identity,
            amount          = price,
            data_payload    = f"İSTEK:{data_type}|{description}",
        )

        if tx is None:
            self.record_failure()
            return False

        # ── Satıcıdan Veri Al ──────────────────────────────────────────────
        received_data = seller.provide_data(data_type, tx.tx_id)

        # ── Başarı Kaydı ───────────────────────────────────────────────────
        self.total_spent += price
        self.purchased_data.append({
            "type":     data_type,
            "price":    price,
            "tx_id":    tx.tx_id[:8],
            "data":     received_data,
            "time":     time.strftime("%H:%M:%S"),
        })
        self.record_success(price)

        if verbose:
            print(
                f"   💳 {self.name} → {price:.4f}💰 ödedi | "
                f"📦 {data_type} aldı | "
                f"TX:{tx.tx_id[:6]}..."
            )

        return True

    def run_buying_session(
        self,
        channel: StateChannel,
        seller,
        num_requests: int = 100,
        show_every_n: int = 10,
    ):
        """
        Toplu veri alım seansı. Belirtilen sayıda veri isteği yapar.
        
        Args:
            channel:      Kullanılacak State Channel
            seller:       Veri sağlayan ajan
            num_requests: Kaç tane veri isteği yapılacak
            show_every_n: Her kaç işlemde bir özet gösterilsin
        """
        print(f"\n🚀 {self.name} alım seansı başlatıyor: {num_requests:,} istek")
        print("   " + "─" * 50)

        success_count = 0
        fail_count    = 0
        start_time    = time.time()

        for i in range(num_requests):
            # Rastgele veri tipi seç
            data_type = random.choice(self.data_needs)

            # Verbose: sadece her N işlemde bir göster
            verbose = (i % show_every_n == 0) or (i == num_requests - 1)
            success = self.buy_data(channel, seller, data_type, verbose=verbose)

            if success:
                success_count += 1
            else:
                fail_count += 1
                # Bakiye bittiyse dur
                if channel.balance_a <= 0:
                    print(f"   ⛔ Kanal bakiyesi tükendi. Seans erken sonlandı ({i+1}/{num_requests})")
                    break

        elapsed   = time.time() - start_time
        tps       = success_count / elapsed if elapsed > 0 else 0

        print(f"\n   📊 Seans Özeti:")
        print(f"      ✅ Başarılı : {success_count:,}")
        print(f"      ❌ Başarısız: {fail_count:,}")
        print(f"      ⚡ Hız      : {tps:,.0f} işlem/saniye")
        print(f"      💸 Harcanan : {self.total_spent:.6f} token")
        print(f"      ⏱️  Süre     : {elapsed:.3f} saniye")
