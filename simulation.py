"""
╔══════════════════════════════════════════════════════════════════════════╗
║                         simulation.py                                    ║
║           AI-Native L3 Mikro-Ödeme Simülasyonu - Ana Program             ║
╚══════════════════════════════════════════════════════════════════════════╝

ÇALIŞTIRMAK İÇİN:
  python simulation.py

PROGRAM AKIŞI:
  1. 🤖 AI ajanları oluştur (Alıcı + Satıcı)
  2. 🔗 Aralarında State Channel aç (L3 kanalı)
  3. ⚡ Binlerce mikro ödeme yap (off-chain, bedava, anlık)
  4. 🔒 Kanalı kapat
  5. 📝 Sadece final bakiyeyi L2'ye yaz (1 işlem!)
  6. 📊 İstatistikleri göster

NEDEN ÖNEMLİ?
  Bu simülasyon, şunu kanıtlar:
  "1000 işlem = 1 blockchain maliyeti"
  Yapay zeka ekonomisi bu sayede mümkün olur.
"""

import time
import os
import sys

# ─── Modülleri İçe Aktar ──────────────────────────────────────────────────────
from agents.data_buyer_ai  import DataBuyerAI
from agents.data_seller_ai import DataSellerAI
from blockchain.mock_l2_rollup import MockL2Rollup


# ─── Terminal Süsleme Araçları ────────────────────────────────────────────────
def header(title: str, width: int = 65):
    """Güzel başlık çerçevesi çizer."""
    print(f"\n{'╔' + '═' * (width - 2) + '╗'}")
    print(f"║  {title.center(width - 4)}  ║")
    print(f"{'╚' + '═' * (width - 2) + '╝'}")

def section(title: str):
    """Bölüm ayırıcı."""
    print(f"\n{'─' * 65}")
    print(f"  🔹 {title}")
    print(f"{'─' * 65}")

def pause(seconds: float = 0.5):
    """Simülasyonu görünür kılmak için küçük bekleme."""
    time.sleep(seconds)


# ─── SENARYO 1: Temel Mikro-Ödeme Simülasyonu ────────────────────────────────
def run_scenario_basic(l2: MockL2Rollup):
    """
    En temel senaryo: 1 alıcı AI, 1 satıcı AI, 200 işlem.
    
    Gösterir:
    - State Channel nasıl açılır?
    - Off-chain işlemler nasıl yapılır?
    - Kanal nasıl kapatılır, L2'ye nasıl yazılır?
    """
    header("SENARYO 1: Temel Mikro-Ödeme", 65)
    print("  Bir Trading Botu, Piyasa Verisi AI'ından sürekli")
    print("  fiyat, risk ve trend bilgisi satın alıyor.")
    pause(0.5)

    # ── 1. Ajanları Oluştur ────────────────────────────────────────────────
    section("Ajanlar Oluşturuluyor")
    buyer  = DataBuyerAI(name="TradingBot-Alpha",  initial_balance=20.0)
    seller = DataSellerAI(name="MarketData-Oracle", initial_balance=5.0, channel_collateral=1.0)
    pause(0.3)

    # ── 2. State Channel Aç ────────────────────────────────────────────────
    section("State Channel Açılıyor (L3 Kanalı)")
    channel = buyer.open_channel_with_seller(seller, deposit_amount=8.0)
    if not channel:
        print("  ❌ Kanal açılamadı! Senaryo atlandı.")
        return
    pause(0.5)

    # ── 3. Off-chain İşlemler Yap ──────────────────────────────────────────
    section("Off-chain Mikro-Ödemeler Başlıyor")
    print("  ⚡ Bu işlemlerin HİÇBİRİ blockchain'e gitmiyor!")
    print("  ⚡ Maliyet: $0.00 | Hız: saniyede binlerce işlem")
    print()
    buyer.run_buying_session(
        channel      = channel,
        seller       = seller,
        num_requests = 200,
        show_every_n = 25,  # Her 25 işlemde bir göster
    )
    pause(0.5)

    # ── 4. Kanalı Kapat ────────────────────────────────────────────────────
    section("Kanal Kapatılıyor")
    final_state = channel.close()
    if not final_state:
        print("  ❌ Kanal kapatılamadı!")
        return
    pause(0.3)

    # ── 5. L2'ye Uzlaşma Yaz ──────────────────────────────────────────────
    section("L2'ye Final Uzlaşma Yazılıyor")
    print(f"  {len(channel.transactions):,} off-chain işlem → 1 L2 kaydı")
    block = l2.settle_channel(channel, final_state)
    pause(0.3)

    # ── 6. Satıcı Kazancını Al ────────────────────────────────────────────
    seller.collect_earnings(channel)
    pause(0.3)

    # ── 7. Özet ───────────────────────────────────────────────────────────
    section("Senaryo 1 Özeti")
    buyer_p  = buyer.get_profile()
    seller_p = seller.get_profile()
    print(f"  Alıcı  ({buyer.name}):")
    print(f"    Satın alınan veri   : {buyer.reputation.successful_payments:,} adet")
    print(f"    Toplam harcama      : {buyer.total_spent:.6f} token")
    print(f"    İtibar skoru        : {buyer_p['reputation']} ({buyer_p['grade']})")
    print()
    print(f"  Satıcı ({seller.name}):")
    print(f"    Karşılanan istek    : {len(seller.served_requests):,} adet")
    print(f"    Toplam kazanç       : {seller.total_earned:.6f} token")
    print(f"    İtibar skoru        : {seller_p['reputation']} ({seller_p['grade']})")


# ─── SENARYO 2: Çoklu Ajan Ekonomisi ─────────────────────────────────────────
def run_scenario_multi_agent(l2: MockL2Rollup):
    """
    Daha gerçekçi senaryo: 3 alıcı AI, 2 satıcı AI, çoklu kanallar.
    
    Gösterir:
    - Birden fazla kanalın eş zamanlı çalışması
    - Farklı AI'ların farklı ihtiyaçları
    - Büyük ölçekli işlem hacmi
    """
    header("SENARYO 2: Çoklu Ajan Ekonomisi", 65)
    print("  3 farklı AI ajanı, 2 veri sağlayıcısından eş zamanlı")
    print("  veri satın alıyor. Toplam binlerce işlem, 4 L2 kaydı.")
    pause(0.5)

    # ── Ajanlar ───────────────────────────────────────────────────────────
    section("6 Ajan Oluşturuluyor")
    buyers = [
        DataBuyerAI("RiskManager-AI",   initial_balance=15.0),
        DataBuyerAI("SentimentBot-v2",  initial_balance=10.0),
        DataBuyerAI("PortfolioOptimizer", initial_balance=12.0),
    ]
    sellers = [
        DataSellerAI("NewsOracle-Pro",   initial_balance=5.0, channel_collateral=1.5),
        DataSellerAI("ChainAnalytics-AI", initial_balance=5.0, channel_collateral=1.0),
    ]
    pause(0.3)

    # ── Her alıcıya bir satıcı eşleştir ───────────────────────────────────
    section("Kanallar Açılıyor")
    pairs = [
        (buyers[0], sellers[0], 5.0,  150),  # (alıcı, satıcı, depozit, istek_sayısı)
        (buyers[1], sellers[1], 4.0,  100),
        (buyers[2], sellers[0], 6.0,  120),
    ]

    for buyer, seller, deposit, num_req in pairs:
        print(f"\n  📡 {buyer.name} ↔ {seller.name}")
        channel = buyer.open_channel_with_seller(seller, deposit_amount=deposit)
        if not channel:
            continue

        # Off-chain işlemler
        buyer.run_buying_session(channel, seller, num_req, show_every_n=50)

        # Kapat ve uzlaş
        final = channel.close()
        if final:
            l2.settle_channel(channel, final)
            seller.collect_earnings(channel)
        pause(0.2)

    # ── Genel Özet ────────────────────────────────────────────────────────
    section("Senaryo 2 - Ekonomi Özeti")
    total_bought = sum(b.reputation.successful_payments for b in buyers)
    total_earned = sum(s.total_earned for s in sellers)
    print(f"  Toplam satın alınan veri: {total_bought:,} adet")
    print(f"  Toplam satıcı kazancı   : {total_earned:.6f} token")
    print(f"  L2'de kayıtlı uzlaşma  : {l2.total_channels_settled} kanal")


# ─── SENARYO 3: Stres Testi ───────────────────────────────────────────────────
def run_scenario_stress_test(l2: MockL2Rollup):
    """
    Performans stres testi: 1 kanal, 10.000 işlem.
    
    Gösterir:
    - State Channel'ın gerçek hız kapasitesi
    - TPS (Transaction Per Second) metriği
    - Blockchain'e kıyasla maliyet tasarrufu
    """
    header("SENARYO 3: Stres Testi (10.000 İşlem)", 65)
    print("  Tek kanal üzerinde 10.000 mikro-ödeme.")
    print("  Blockchain'deki maliyetle karşılaştırma yapılacak.")
    pause(0.5)

    section("Stres Testi Hazırlığı")
    buyer  = DataBuyerAI("StressTest-Buyer",  initial_balance=50.0)
    seller = DataSellerAI("StressTest-Seller", initial_balance=5.0, channel_collateral=2.0)

    channel = buyer.open_channel_with_seller(seller, deposit_amount=45.0)
    if not channel:
        print("  ❌ Kanal açılamadı!")
        return

    section("10.000 İşlem Başlıyor...")
    start = time.time()
    buyer.run_buying_session(
        channel      = channel,
        seller       = seller,
        num_requests = 10_000,
        show_every_n = 2_000,  # Her 2000 işlemde bir göster
    )
    total_time = time.time() - start

    final = channel.close()
    if final:
        l2.settle_channel(channel, final)

    # ── Karşılaştırma Tablosu ─────────────────────────────────────────────
    section("Maliyet Karşılaştırması")
    tx_count     = len(channel.transactions)
    eth_cost_usd = tx_count * 5.00     # L1: $5/işlem
    l2_cost_usd  = tx_count * 0.01     # L2: $0.01/işlem
    l3_cost_usd  = 0.000001            # L3: sadece 1 L2 kaydı
    tps          = tx_count / total_time if total_time > 0 else 0

    print(f"  {'Katman':<20} {'Maliyet':<20} {'Hız'}")
    print(f"  {'─'*20} {'─'*20} {'─'*15}")
    print(f"  {'Ethereum L1':<20} {'${:,.2f}'.format(eth_cost_usd):<20} ~15 TPS")
    print(f"  {'L2 (Arbitrum)':<20} {'${:,.2f}'.format(l2_cost_usd):<20} ~2,000 TPS")
    print(f"  {'AI-Native L3':<20} {'${:.6f}'.format(l3_cost_usd):<20} {tps:,.0f} TPS ⚡")
    print()
    print(f"  💰 L1'e göre tasarruf: ${eth_cost_usd - l3_cost_usd:,.2f}")
    print(f"  💰 L2'ye göre tasarruf: ${l2_cost_usd - l3_cost_usd:,.2f}")
    print(f"  ⚡ Gerçekleşen hız    : {tps:,.0f} TPS")


# ─── ANA PROGRAM ──────────────────────────────────────────────────────────────
def main():
    """Simülasyonu başlatir ve tüm senaryolari sirayla çalistirir."""

    # Windows terminal için UTF-8 encoding zorla
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    # Hosgeldin Ekrani
    os.system("cls" if os.name == "nt" else "clear")
    print()
    print("  +============================================================+")
    print("  |    [AI] AI-NATIVE LAYER 3 MIKRO-ODEME SIMULASYONU [AI]    |")
    print("  |                                                            |")
    print("  |   Yapay Zeka Ajanlari Arasi Off-chain Odeme Sistemi       |")
    print("  |   State Channel  |  Zero-Knowledge  |  L2 Settlement      |")
    print("  +============================================================+")
    print()
    print("  Bu simulasyon sunu kanitlar:")
    print("  [OK] AI'lar birbirine blockchain olmadan odeme yapabilir")
    print("  [OK] 10.000 islem = 1 blockchain kaydi")
    print("  [OK] Maliyet: neredeyse $0.00")
    print()
    input("  > Baslamak icin ENTER'a bas...")

    # ── L2 Rollup Başlat ──────────────────────────────────────────────────
    # Tüm senaryolar aynı L2 defterini paylaşır
    l2 = MockL2Rollup(ledger_file="l2_ledger.json")

    # ── Senaryoları Çalıştır ──────────────────────────────────────────────
    try:
        run_scenario_basic(l2)
        pause(1.0)
        input("\n  ▶ Senaryo 2 için ENTER'a bas...")

        run_scenario_multi_agent(l2)
        pause(1.0)
        input("\n  ▶ Stres Testi için ENTER'a bas...")

        run_scenario_stress_test(l2)

    except KeyboardInterrupt:
        print("\n\n  ⚠️  Simülasyon kullanıcı tarafından durduruldu.")

    # ── Son Rapor ─────────────────────────────────────────────────────────
    header("GENEL SİMÜLASYON RAPORU", 65)

    summary = l2.get_summary()
    print(f"  📊 L2 Ağı İstatistikleri:")
    for key, val in summary.items():
        print(f"     {key:<25} : {val}")

    print()
    l2.print_ledger()

    print()
    print("  ✅ Simülasyon tamamlandı!")
    print(f"  📁 L2 defter dosyası kaydedildi: l2_ledger.json")
    print()
    print("  Bu projenin gerçek dünya versiyonu:")
    print("  • Ethereum üzerinde çalışırdı (veya Arbitrum/zkSync)")
    print("  • AI ajanları ECDSA ile imzalardı (gerçek kriptografi)")
    print("  • State channel'lar akıllı sözleşme (Solidity) ile yönetilirdi")
    print("  • ZK-proof ile L1'e yazılırdı (sıfır bilgi kanıtı)")
    print()


if __name__ == "__main__":
    main()
