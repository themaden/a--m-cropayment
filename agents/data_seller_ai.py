"""
╔══════════════════════════════════════════════════════════════════════════╗
║                    agents/data_seller_ai.py                              ║
║              Veri Satan Yapay Zeka Ajanı                                 ║
╚══════════════════════════════════════════════════════════════════════════╝

AMAÇ:
  Bu ajan, bir "tedarikçi AI"dır. Ödeme aldığında veri sağlar.
  Gerçek dünya örnekleri:
  
    - Piyasa Verisi API AI    → Fiyat akışı satar
    - Tıbbi Görüntü AI        → Radyoloji görüntüsü satar
    - Haber Özeti AI          → NLP ile özet üretip satar
    - On-chain Analiz AI      → Blockchain verisi analiz edip satar
    - GPU Kiralama AI         → Hesaplama gücü satar

DAVRANIŞ:
  1. Kanal üzerinden gelen ödeme isteklerini dinler
  2. Ödeme başarılı ise veri sağlar
  3. Kazancını takip eder
  4. Kötü niyetli istekleri (imza hatası, yetersiz bakiye) reddeder
"""

import time
import random
from typing import Dict, List, Optional
from dataclasses import dataclass

from agents.base_agent import BaseAgent
from core.state_channel import StateChannel


# ─── Sahte Veri Üreteci ──────────────────────────────────────────────────────
# Gerçekte bu bir API çağrısı, DB sorgusu veya ML inference olurdu.
# Biz rastgele fakat anlamlı görünen veriler üretiyoruz.

def _generate_price_data() -> str:
    btc = round(random.uniform(95000, 105000), 2)
    eth = round(random.uniform(3200, 3800), 2)
    return f"BTC: ${btc:,} | ETH: ${eth:,} | Zaman: {time.strftime('%H:%M:%S')}"

def _generate_news_summary() -> str:
    news = [
        "Fed faiz kararı: 0.25 bp indirim beklentisi kripto piyasayı yukarı itti.",
        "Bitcoin ETF günlük girişleri $500M'u aştı, kurumsal talep artıyor.",
        "Ethereum L2 işlem hacmi tüm zamanların rekorunu kırdı.",
        "SEC, yeni stablecoin düzenlemesini açıkladı.",
        "Solana ağında 5 dakikalık kesinti rapor edildi.",
    ]
    return random.choice(news)

def _generate_risk_score() -> str:
    score = random.uniform(10, 90)
    level = "DÜŞÜK" if score < 30 else "ORTA" if score < 70 else "YÜKSEK"
    return f"Risk Skoru: {score:.1f}/100 | Seviye: {level} | Güven Aralığı: %{random.randint(80,99)}"

def _generate_market_trend() -> str:
    trend = random.choice(["BOĞA 📈", "AYI 📉", "YAN 📊"])
    change = round(random.uniform(-8, 12), 2)
    return f"24h Trend: {trend} | Değişim: {change:+.2f}% | Hacim: ${random.randint(10,100)}B"

def _generate_wallet_activity() -> str:
    wallet = "0x" + "".join(random.choices("abcdef0123456789", k=8)) + "..."
    amount = round(random.uniform(100, 10000), 1)
    coin   = random.choice(["BTC", "ETH", "SOL", "BNB"])
    return f"Büyük Transfer: {wallet} → {amount} {coin} taşındı"

def _generate_sentiment() -> str:
    score = random.uniform(-1, 1)
    label = "POZİTİF 😊" if score > 0.2 else "NEGATİF 😟" if score < -0.2 else "NÖTR 😐"
    return f"Sosyal Medya Sentiment: {label} (Skor: {score:+.3f})"

def _generate_onchain_metric() -> str:
    active = random.randint(500_000, 2_000_000)
    nvt    = round(random.uniform(50, 200), 1)
    return f"Aktif Adres: {active:,} | NVT Oranı: {nvt} | Miner Geliri: ${random.randint(20,50)}M"


# Veri üreteci fonksiyon haritası
DATA_GENERATORS: Dict[str, callable] = {
    "fiyat_verisi":      _generate_price_data,
    "haber_ozeti":       _generate_news_summary,
    "risk_analizi":      _generate_risk_score,
    "piyasa_trendi":     _generate_market_trend,
    "wallet_aktivitesi": _generate_wallet_activity,
    "duygu_analizi":     _generate_sentiment,
    "onchain_metrik":    _generate_onchain_metric,
}


# ─── Satıcı AI Sınıfı ────────────────────────────────────────────────────────
class DataSellerAI(BaseAgent):
    """
    Ödeme karşılığında veri sağlayan AI ajan.
    
    Bu ajan pasif çalışır: bir kanal üzerinden ödeme geldiğinde
    otomatik olarak veri üretir ve gönderir.
    """

    def __init__(self, name: str, initial_balance: float = 10.0, channel_collateral: float = 2.0):
        """
        Args:
            name:               Ajanın adı
            initial_balance:    Başlangıç cüzdan bakiyesi
            channel_collateral: Kanal açıldığında kilitlenen teminat miktarı
                                (Satıcı da kanala token koyar, güvenlik için)
        """
        super().__init__(name, initial_balance)
        self.role = "SATICI AI"

        # ── Satıcıya Özel Özellikler ───────────────────────────────────────
        self.channel_collateral = channel_collateral  # Kanala koyduğu teminat
        self.total_earned       = 0.0                 # Toplam kazanılan token
        self.served_requests: List[dict] = []         # Karşılanan istek geçmişi
        self.available_data     = list(DATA_GENERATORS.keys())  # Sunabildiği veri tipleri

        # ── Fiyatlandırma ─────────────────────────────────────────────────
        # İtibar yükseldikçe fiyatı hafifçe artırabiliriz (premium satıcı)
        self.price_multiplier = 1.0

        print(f"   📦 Sunulan Veri Tipleri: {len(self.available_data)} çeşit")
        print(f"   🔒 Kanal Teminatı: {channel_collateral:.4f} token")

    def provide_data(self, data_type: str, tx_id: str) -> str:
        """
        Ödeme alındıktan sonra istenilen veriyi üretip döndürür.
        
        Gerçek sistemde bu fonksiyon:
          - Bir veritabanına sorgu atardı
          - Dış API'ye istek yapardı
          - ML modeli inference çalıştırırdı
          - IPFS'ten veri çekerdi
        
        Args:
            data_type: İstenilen veri kategorisi
            tx_id:     Bağlı işlem ID'si (takip için)
        
        Returns:
            str: Üretilen veri
        """
        # Veri tipini destekliyor muyuz?
        if data_type not in DATA_GENERATORS:
            return f"HATA: '{data_type}' verisi sunulmamaktadır."

        # Veriyi üret
        generator = DATA_GENERATORS[data_type]
        data      = generator()

        # Kaydı tut
        self.served_requests.append({
            "tx_id":     tx_id[:8],
            "data_type": data_type,
            "time":      time.strftime("%H:%M:%S"),
        })

        # İtibar güncelle
        self.record_success(0.0001)  # Satıcı tarafında da başarı kaydı

        return data

    def collect_earnings(self, channel: StateChannel):
        """
        Kanal kapandığında kazanılan token miktarını hesaplar ve
        cüzdana aktarır (settlement sonrası).
        
        Args:
            channel: Kapatılan State Channel
        """
        # Satıcı B ajanı olduğu için balance_b'yi alıyoruz
        earned = channel.balance_b - channel.initial_balance_b
        
        if earned > 0:
            self.total_earned   += earned
            self.wallet_balance += channel.balance_b
            print(f"\n   💰 {self.name} kazancı cüzdana aktarıldı:")
            print(f"      Kanal final bakiyesi : {channel.balance_b:.6f} token")
            print(f"      Net kazanç           : +{earned:.6f} token")
            print(f"      Toplam cüzdan bakiyesi: {self.wallet_balance:.6f} token")
        else:
            print(f"\n   ℹ️  {self.name}: Bu kanaldan net kazanç yok ({earned:.6f})")

    def get_earnings_report(self) -> dict:
        """Satıcının gelir raporunu döndürür."""
        return {
            "seller_name":      self.name,
            "total_requests":   len(self.served_requests),
            "total_earned":     self.total_earned,
            "wallet_balance":   self.wallet_balance,
            "reputation_score": self.reputation.score,
            "reputation_grade": self.reputation.grade,
        }
