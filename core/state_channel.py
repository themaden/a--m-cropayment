"""
╔══════════════════════════════════════════════════════════════════════════╗
║                    core/state_channel.py                                 ║
║                  Durum Kanalı (State Channel) Motoru                     ║
╚══════════════════════════════════════════════════════════════════════════╝

AMAÇ:
  Bu, projenin en kritik dosyasıdır. "State Channel" blockchain'e
  hiç yazmadan iki AI ajanının birbiriyle sonsuz sayıda işlem yapmasını
  sağlayan mekanizmadır.

MANTIK:
  Düşün ki iki kişi kafe hesabını anlaşarak açıyor:
    1. Her ikisi de başlangıçta ortak kasaya para koyar (channel_open)
    2. Gün boyunca birbirlerine hesap yazarlar (transfer - off-chain!)
    3. Gün sonunda kasiyer sadece NET bakiyeyi görür (channel_close → L2'ye yaz)

  10.000 içecek siparişi = sadece 1 kez kasaya gidilir.
  İşte State Channel'ın gücü bu!

DURUM MAKİNESİ:
  CREATED → OPEN → CLOSED
  (Oluşturuldu → Açık ve İşlem Yapıyor → Kapatıldı ve Uzlaşıldı)
"""

import uuid
import time
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum

from core.crypto import sign_message, verify_signature, compute_transaction_hash


# ─── Durum Kanalının Olası Durumları ─────────────────────────────────────────
class ChannelStatus(Enum):
    """
    Bir State Channel'ın yaşam döngüsündeki adımlar.
    
    CREATED : Kanal nesnesi oluşturuldu ama henüz aktif değil.
    OPEN    : Kanal aktif, AI'lar birbirleriyle işlem yapabilir.
    CLOSED  : Kanal kapatıldı, net bakiye L2'ye gönderildi.
    DISPUTED: Bir taraf itiraz etti (bu prototipte simüle etmiyoruz).
    """
    CREATED  = "CREATED"
    OPEN     = "OPEN"
    CLOSED   = "CLOSED"
    DISPUTED = "DISPUTED"


# ─── Tek Bir Off-Chain İşlem Modeli ──────────────────────────────────────────
@dataclass
class OffChainTransaction:
    """
    İki AI ajanı arasındaki tek bir mikro-ödeme kaydı.
    
    Bu işlem BLOCKCHAIN'E GİTMEZ. Sadece her iki ajanın belleğinde
    (RAM'inde) tutulur. Kanalın tüm geçmişini oluşturan yapı taşı budur.
    
    tx_id        : Benzersiz işlem kimliği (UUID)
    sequence_num : Kaçıncı işlem olduğu (sıralama için kritik!)
    sender_addr  : Gönderen AI'ın cüzdan adresi
    receiver_addr: Alıcı AI'ın cüzdan adresi
    amount       : Transfer edilen miktar (küçük ondalık sayı)
    data_payload : Ödeme karşılığında alınan/verilen veri
    timestamp    : İşlem zamanı (Unix timestamp)
    signature    : Gönderenin dijital imzası (sahtecilik imkansız)
    tx_hash      : Tüm verinin SHA-256 hash'i (bütünlük kontrolü)
    """
    tx_id:         str
    sequence_num:  int
    sender_addr:   str
    receiver_addr: str
    amount:        float
    data_payload:  str
    timestamp:     float
    signature:     str
    tx_hash:       str


# ─── State Channel Durum Kaydı ───────────────────────────────────────────────
@dataclass
class ChannelState:
    """
    Kanalın anlık durumunu özetleyen kayıt.
    Her başarılı işlemden sonra bu durum güncellenir.
    
    Kanal kapatılırken, bu durum blockchain'e (L2'ye) yazılan
    tek kayıt olur. 10.000 işlem yerine sadece bu 1 kayıt gider!
    
    balance_a : A ajanının kalan bakiyesi
    balance_b : B ajanının kalan bakiyesi
    nonce     : Kaçıncı durum güncellemesi (en yüksek nonce = en güncel)
    """
    balance_a:    float
    balance_b:    float
    nonce:        int
    channel_id:   str
    timestamp:    float


# ─── Ana State Channel Sınıfı ────────────────────────────────────────────────
class StateChannel:
    """
    İki AI ajanı arasındaki özel ödeme kanalı.
    
    Bu sınıf, iki ajanın blockchain'e hiç dokunmadan birbirleriyle
    milyonlarca işlem yapmasını sağlar. Her işlem:
      1. İmzalanır (kriptografik güvenlik)
      2. Doğrulanır (sahtecilik engellenir)
      3. Sadece bellekte saklanır (hız!)
    
    Kanal kapandığında SADECE net bakiye L2'ye gider.
    """

    def __init__(
        self,
        agent_a_identity,    # A ajanının kimliği (AgentIdentity nesnesi)
        agent_b_identity,    # B ajanının kimliği (AgentIdentity nesnesi)
        initial_balance_a: float,   # A'nın kanala koyduğu başlangıç miktarı
        initial_balance_b: float,   # B'nin kanala koyduğu başlangıç miktarı
    ):
        # ── Kanal Kimliği ──────────────────────────────────────────────────
        self.channel_id = str(uuid.uuid4())

        # ── Ajan Kimlikleri ────────────────────────────────────────────────
        self.agent_a = agent_a_identity
        self.agent_b = agent_b_identity

        # ── Bakiyeler ──────────────────────────────────────────────────────
        # Başlangıç bakiyelerini kayıt altına al (uzlaşmada lazım olur)
        self.initial_balance_a = initial_balance_a
        self.initial_balance_b = initial_balance_b
        self.balance_a = initial_balance_a   # A'nın güncel bakiyesi
        self.balance_b = initial_balance_b   # B'nin güncel bakiyesi

        # ── İşlem Geçmişi ──────────────────────────────────────────────────
        # Tüm off-chain işlemler burada birikir (blockchain'e gitmez!)
        self.transactions: List[OffChainTransaction] = []

        # ── Durum Yönetimi ─────────────────────────────────────────────────
        self.status       = ChannelStatus.CREATED
        self.sequence_num = 0          # Her işlemde +1 artar
        self.nonce        = 0          # Her durum güncellemesinde +1 artar
        self.created_at   = time.time()
        self.closed_at: Optional[float] = None

        # ── İstatistikler ──────────────────────────────────────────────────
        self.total_volume = 0.0        # Kanaldan geçen toplam token miktarı
        self.failed_tx_count = 0       # Başarısız işlem sayısı

        print(f"  🔗 State Channel oluşturuldu: {self.channel_id[:8]}...")
        print(f"     {agent_a_identity.address[:12]}... ↔ {agent_b_identity.address[:12]}...")
        print(f"     Başlangıç bakiyeleri: A={initial_balance_a:.4f} | B={initial_balance_b:.4f}")

    # ── Kanalı Aç ──────────────────────────────────────────────────────────────
    def open(self) -> bool:
        """
        Kanalı aktif hale getirir.
        
        Gerçek sistemde bu adım L1/L2 üzerinde bir "lock" işlemi içerir:
        Her iki taraf başlangıç bakiyelerini akıllı sözleşmeye (smart contract)
        kilitler. Böylece hiçbiri kaçamaz. Biz bunu simüle ediyoruz.
        
        Returns:
            bool: True ise başarıyla açıldı
        """
        if self.status != ChannelStatus.CREATED:
            print(f"  ❌ Kanal zaten {self.status.value} durumunda, açılamaz!")
            return False

        self.status = ChannelStatus.OPEN
        print(f"\n  ✅ Kanal AÇILDI → {self.channel_id[:8]}...")
        print(f"     Toplam kilitli miktar: {self.initial_balance_a + self.initial_balance_b:.4f} token")
        return True

    # ── Off-Chain Transfer (Ana Fonksiyon!) ────────────────────────────────────
    def transfer(
        self,
        sender_identity,      # Gönderen ajanın kimliği
        amount: float,        # Transfer miktarı (çok küçük olabilir: 0.0001)
        data_payload: str,    # Ödeme karşılığında alınan veri
    ) -> Optional[OffChainTransaction]:
        """
        İKİ AI AJANI ARASINDA ANLIK VE BEDAVA TRANSFER!
        
        Bu fonksiyon çağrıldığında:
          - Blockchain'e HİÇ GİTMEZ → Gas ücreti: $0.00
          - İşlem süresi: ~0.0001 saniye (sadece RAM işlemi)
          - Güvenlik: SHA-256 imza ile korunuyor
        
        İŞLEM ADIMLARI:
          1. Kanalın açık olduğunu kontrol et
          2. Gönderenin kim olduğunu belirle (A mı B mi?)
          3. Bakiye yeterli mi? (yetersizse işlemi reddet)
          4. İşlem verisini hazırla
          5. Gönderenin private key'i ile imzala
          6. İmzayı doğrula (sahtecilik kontrolü)
          7. Bakiyeleri güncelle
          8. İşlemi geçmişe kaydet
        
        Args:
            sender_identity: Gönderen ajanın AgentIdentity nesnesi
            amount:          Transfer edilecek token miktarı
            data_payload:    Ödeme karşılığında alınan/verilen veri açıklaması
        
        Returns:
            OffChainTransaction: Başarılıysa işlem kaydı, değilse None
        """
        # ── Adım 1: Kanal Durumu Kontrolü ─────────────────────────────────
        if self.status != ChannelStatus.OPEN:
            print(f"  ❌ Kanal açık değil! Durum: {self.status.value}")
            self.failed_tx_count += 1
            return None

        # ── Adım 2: Gönderen/Alıcı Belirleme ─────────────────────────────
        if sender_identity.address == self.agent_a.address:
            sender  = self.agent_a
            receiver = self.agent_b
            # A'nın bakiyesi azalır, B'ninki artar
            sender_balance   = self.balance_a
            receiver_balance = self.balance_b
            is_a_to_b = True
        elif sender_identity.address == self.agent_b.address:
            sender   = self.agent_b
            receiver = self.agent_a
            sender_balance   = self.balance_b
            receiver_balance = self.balance_a
            is_a_to_b = False
        else:
            print(f"  ❌ Bilinmeyen gönderen! Bu ajan bu kanalda değil.")
            self.failed_tx_count += 1
            return None

        # ── Adım 3: Bakiye Kontrolü ───────────────────────────────────────
        if amount <= 0:
            print(f"  ❌ Geçersiz miktar: {amount}")
            self.failed_tx_count += 1
            return None

        if sender_balance < amount:
            print(f"  ❌ Yetersiz bakiye! Mevcut: {sender_balance:.6f}, İstenen: {amount:.6f}")
            self.failed_tx_count += 1
            return None

        # ── Adım 4: İşlem Verisi Hazırlama ───────────────────────────────
        self.sequence_num += 1
        timestamp = time.time()

        tx_data_for_signing = {
            "channel_id":   self.channel_id,
            "sequence_num": self.sequence_num,
            "sender":       sender.address,
            "receiver":     receiver.address,
            "amount":       amount,
            "data":         data_payload,
            "timestamp":    timestamp,
        }

        # ── Adım 5: Dijital İmza ──────────────────────────────────────────
        # Gönderen, private key'i ile bu işlemi imzalar.
        # "Ben bu işlemi onaylıyorum" demiş olur.
        signature = sign_message(sender.private_key, tx_data_for_signing)

        # ── Adım 6: İmza Doğrulama ────────────────────────────────────────
        is_valid = verify_signature(
            sender.public_key,
            sender.private_key,
            tx_data_for_signing,
            signature
        )
        if not is_valid:
            print(f"  ❌ İmza doğrulanamadı! İşlem reddedildi.")
            self.failed_tx_count += 1
            return None

        # ── Adım 7: Bakiyeleri Güncelle ───────────────────────────────────
        if is_a_to_b:
            self.balance_a -= amount
            self.balance_b += amount
        else:
            self.balance_b -= amount
            self.balance_a += amount

        self.total_volume += amount
        self.nonce += 1

        # ── Adım 8: İşlem Kaydını Oluştur ve Sakla ───────────────────────
        tx_hash = compute_transaction_hash(tx_data_for_signing)

        transaction = OffChainTransaction(
            tx_id         = str(uuid.uuid4()),
            sequence_num  = self.sequence_num,
            sender_addr   = sender.address,
            receiver_addr = receiver.address,
            amount        = amount,
            data_payload  = data_payload,
            timestamp     = timestamp,
            signature     = signature,
            tx_hash       = tx_hash,
        )
        self.transactions.append(transaction)

        return transaction

    # ── Kanalı Kapat ve Uzlaş ──────────────────────────────────────────────────
    def close(self) -> Optional[ChannelState]:
        """
        Kanalı kapatır ve final durumu döndürür.
        
        Bu final durum, L2'ye (mock_l2_rollup.py) gönderilecek TEK kayıttır.
        Kaçtane işlem yapılmış olursa olsun, sadece BU tek veri L2'ye gider.
        
        ÖRNEK:
          - 50.000 off-chain işlem yapıldı
          - Tüm bu işlemler: tek bir ChannelState olarak L2'ye gider
          - L2 ücreti: 1 işlem ücreti (50.000 değil!)
        
        Returns:
            ChannelState: Final bakiye durumu (L2'ye yazılacak veri)
        """
        if self.status != ChannelStatus.OPEN:
            print(f"  ❌ Kanal zaten {self.status.value} durumunda!")
            return None

        self.status   = ChannelStatus.CLOSED
        self.closed_at = time.time()

        # Toplam çalışma süresi
        duration = self.closed_at - self.created_at

        final_state = ChannelState(
            balance_a  = self.balance_a,
            balance_b  = self.balance_b,
            nonce      = self.nonce,
            channel_id = self.channel_id,
            timestamp  = self.closed_at,
        )

        print(f"\n  🔒 Kanal KAPATILDI → {self.channel_id[:8]}...")
        print(f"     Toplam işlem sayısı : {len(self.transactions):,}")
        print(f"     Toplam hacim        : {self.total_volume:.6f} token")
        print(f"     Çalışma süresi      : {duration:.2f} saniye")
        print(f"     Final bakiye A      : {self.balance_a:.6f} token")
        print(f"     Final bakiye B      : {self.balance_b:.6f} token")
        print(f"     L2'ye yazılacak veri: 1 kayıt (vs {len(self.transactions):,} işlem!)")

        return final_state

    # ── Özet İstatistik ────────────────────────────────────────────────────────
    def get_stats(self) -> dict:
        """Kanalın anlık istatistiklerini döndürür."""
        return {
            "channel_id":       self.channel_id[:8],
            "status":           self.status.value,
            "tx_count":         len(self.transactions),
            "total_volume":     self.total_volume,
            "balance_a":        self.balance_a,
            "balance_b":        self.balance_b,
            "failed_tx":        self.failed_tx_count,
        }
