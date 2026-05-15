"""
╔══════════════════════════════════════════════════════════════════════════╗
║                    blockchain/mock_l2_rollup.py                          ║
║              Sahte L2 Ana Ağ Simülasyonu (Settlement Layer)              ║
╚══════════════════════════════════════════════════════════════════════════╝

AMAÇ:
  Gerçek sistemde bu, Arbitrum / zkSync / StarkNet gibi bir L2 ağı olurdu.
  Biz bir Python dict + dosyaya yazma ile bunu simüle ediyoruz.
  
  Bu katmanın TEK görevi: State Channel kapatıldığında gelen
  "final bakiye" verisini kalıcı olarak kaydetmek.

GERÇEK HAYATTA OLAN:
  1. State Channel kapandığında iki taraf final bakiyeyi imzalar.
  2. Bu imzalı veri, L2 akıllı sözleşmesine (smart contract) gönderilir.
  3. Akıllı sözleşme bakiyeleri günceller ve her iki tarafa öder.
  4. L2 ise bunu periyodik olarak (batch rollup) L1 Ethereum'a gönderir.
  
  SONUÇ: 10.000 AI işlemi = 1 Ethereum L1 işlemi ✅

BURADAKI SİMÜLASYON:
  - Gerçek ağ yoktur, sadece bellekteki bir "blok listesi" var.
  - Veriler dosyaya da yazılır (l2_ledger.json) ki kalıcı olsun.
"""

import json
import time
import os
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional

from core.state_channel import ChannelState
from core.crypto import compute_transaction_hash


# ─── L2 Bloğu (Kaydedilen Uzlaşma Birimi) ────────────────────────────────────
@dataclass
class L2Block:
    """
    L2 defterindeki tek bir kayıt. Gerçek L2'deki "blok" a benzer.
    
    block_id         : Bloğun benzersiz numarası
    channel_id       : Hangi kanalın kapatıldığı
    final_balance_a  : A ajanının final bakiyesi
    final_balance_b  : B ajanının final bakiyesi
    total_tx_count   : Kanalda yapılan toplam off-chain işlem sayısı
    total_volume     : Kanaldan geçen toplam hacim
    settlement_hash  : Bu uzlaşmanın SHA-256 hash'i (tahrifat koruması)
    timestamp        : Uzlaşma zamanı
    l1_batch_id      : Hangi L1 batch'ine dahil edildi (simülasyon)
    """
    block_id:         int
    channel_id:       str
    final_balance_a:  float
    final_balance_b:  float
    total_tx_count:   int
    total_volume:     float
    settlement_hash:  str
    timestamp:        float
    l1_batch_id:      Optional[int] = None  # L1'e henüz gönderilmediyse None


# ─── Mock L2 Rollup Ana Sınıfı ────────────────────────────────────────────────
class MockL2Rollup:
    """
    Yapay L2 ağı. State Channel'ların final uzlaşmalarını kaydeder.
    
    Bu sınıf şu soruya cevap verir:
    "10.000 off-chain işlem bitti, şimdi bu sonucu nereye yazıyoruz?"
    İşte buraya: bu sahte L2 defterine.
    
    ÖZELLİKLER:
    - İşlemleri bellekte tutar (bloklar listesi)
    - JSON dosyasına yedekler (kalıcı kayıt)
    - Belirli aralıklarla L1'e "batch" gönderir (simülasyon)
    - İstatistikler sunar
    """

    def __init__(self, ledger_file: str = "l2_ledger.json"):
        """
        Args:
            ledger_file: Verilerin kalıcı kaydedileceği JSON dosyası
        """
        self.ledger_file   = ledger_file
        self.blocks: List[L2Block] = []        # Tüm uzlaşma blokları
        self.pending_l1_batch: List[L2Block] = []  # L1'e gönderilmeyi bekleyenler
        self.l1_batch_counter = 0              # Kaçıncı L1 batch'i
        self.l1_batch_size    = 10             # Her kaç blokta bir L1'e gönder

        # Defterin toplam istatistikleri
        self.total_channels_settled = 0
        self.total_tx_processed     = 0
        self.total_volume_settled   = 0.0

        print(f"\n🔗 Mock L2 Rollup başlatıldı")
        print(f"   Defter dosyası: {ledger_file}")
        print(f"   L1 batch boyutu: her {self.l1_batch_size} uzlaşmada bir")

    def settle_channel(
        self,
        channel,            # Kapatılan StateChannel nesnesi
        channel_state: ChannelState,  # Final durum (balance_a, balance_b vb.)
    ) -> L2Block:
        """
        Kapatılan kanalın final durumunu L2 defterine yazar.
        
        BU FONKSİYON = Gerçek L2'de "smart contract'a yazma" işlemi
        
        10.000 işlem → sadece bu 1 fonksiyon çağrısı L2'ye gider!
        
        Args:
            channel:       Kapatılan StateChannel nesnesi (istatistikler için)
            channel_state: ChannelState (final bakiyeler)
        
        Returns:
            L2Block: Oluşturulan uzlaşma bloğu
        """
        print(f"\n📝 L2 Uzlaşması başlatılıyor...")
        print(f"   Kanal ID : {channel.channel_id[:16]}...")

        # ── Uzlaşma Hash'i Hesapla ─────────────────────────────────────────
        # Bu hash, uzlaşma verisinin değişmediğini kanıtlar.
        settlement_data = {
            "channel_id":    channel.channel_id,
            "balance_a":     channel_state.balance_a,
            "balance_b":     channel_state.balance_b,
            "nonce":         channel_state.nonce,
            "timestamp":     channel_state.timestamp,
            "tx_count":      len(channel.transactions),
        }
        settlement_hash = compute_transaction_hash(settlement_data)

        # ── L2 Bloğu Oluştur ──────────────────────────────────────────────
        block = L2Block(
            block_id         = len(self.blocks) + 1,
            channel_id       = channel.channel_id,
            final_balance_a  = channel_state.balance_a,
            final_balance_b  = channel_state.balance_b,
            total_tx_count   = len(channel.transactions),
            total_volume     = channel.total_volume,
            settlement_hash  = settlement_hash,
            timestamp        = channel_state.timestamp,
        )

        # ── Deftere Ekle ──────────────────────────────────────────────────
        self.blocks.append(block)
        self.pending_l1_batch.append(block)

        # ── İstatistik Güncelle ───────────────────────────────────────────
        self.total_channels_settled += 1
        self.total_tx_processed     += len(channel.transactions)
        self.total_volume_settled   += channel.total_volume

        print(f"   ✅ L2 Defterine yazıldı: Blok #{block.block_id}")
        print(f"   📊 Uzlaşılan işlem sayısı: {block.total_tx_count:,}")
        print(f"   🔒 Settlement Hash: {settlement_hash[:16]}...")

        # ── Dosyaya Kaydet ────────────────────────────────────────────────
        self._save_to_file()

        # ── L1 Batch Kontrolü ─────────────────────────────────────────────
        # Yeterli blok birikti mi? Varsa L1'e gönder (simülasyon)
        if len(self.pending_l1_batch) >= self.l1_batch_size:
            self._flush_to_l1()

        return block

    def _flush_to_l1(self):
        """
        Bekleyen L2 bloklarını L1 Ethereum'a (simülasyon) batch olarak gönderir.
        
        GERÇEK HAYATTA:
          - zkRollup: ZK-SNARK kanıtı + kompakt state diff L1'e gönderilir.
          - Optimistic Rollup: State diff + 7 günlük fraud-proof süresi başlar.
          - Maliyet: Bu N blok için SADECE 1 L1 işlem ücreti ödenir!
        """
        self.l1_batch_counter += 1
        count = len(self.pending_l1_batch)

        # Batch içindeki tüm blokları işaretle
        for block in self.pending_l1_batch:
            block.l1_batch_id = self.l1_batch_counter

        print(f"\n🌐 L1 Ethereum'a Batch Gönderildi!")
        print(f"   Batch #{self.l1_batch_counter}: {count} kanal uzlaşması")
        print(f"   💡 Gerçek maliyet: 1 L1 işlemi (vs {count} ayrı işlem!)")

        self.pending_l1_batch.clear()
        self._save_to_file()

    def _save_to_file(self):
        """L2 defterini JSON dosyasına kalıcı olarak kaydeder."""
        try:
            data = {
                "l2_rollup_stats": {
                    "total_channels":  self.total_channels_settled,
                    "total_tx":        self.total_tx_processed,
                    "total_volume":    self.total_volume_settled,
                    "l1_batches_sent": self.l1_batch_counter,
                    "last_updated":    time.strftime("%Y-%m-%d %H:%M:%S"),
                },
                "blocks": [asdict(b) for b in self.blocks]
            }
            with open(self.ledger_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"   ⚠️  Dosyaya yazılamadı: {e}")

    def get_summary(self) -> dict:
        """L2 ağının genel istatistiklerini döndürür."""
        return {
            "toplam_kanal"    : self.total_channels_settled,
            "toplam_islem"    : self.total_tx_processed,
            "toplam_hacim"    : f"{self.total_volume_settled:.6f} token",
            "l1_batch_sayisi" : self.l1_batch_counter,
            "bekleyen_blok"   : len(self.pending_l1_batch),
        }

    def print_ledger(self):
        """L2 defterinin tüm kayıtlarını ekrana güzel biçimde yazar."""
        print(f"\n{'═'*65}")
        print(f"  📒 L2 ROLLUP DEFTERİ  ({len(self.blocks)} kayıt)")
        print(f"{'═'*65}")
        for block in self.blocks:
            print(f"  Blok #{block.block_id:03d} | Kanal: {block.channel_id[:10]}...")
            print(f"  ├── Off-chain işlemler: {block.total_tx_count:,}")
            print(f"  ├── Toplam hacim      : {block.total_volume:.6f}")
            print(f"  ├── Final Bakiye A    : {block.final_balance_a:.6f}")
            print(f"  ├── Final Bakiye B    : {block.final_balance_b:.6f}")
            l1 = f"Batch #{block.l1_batch_id}" if block.l1_batch_id else "Bekliyor..."
            print(f"  └── L1 Durumu         : {l1}")
            print()
        print(f"{'═'*65}")
