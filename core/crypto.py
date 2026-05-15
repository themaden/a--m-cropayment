"""
╔══════════════════════════════════════════════════════════════════════════╗
║                    core/crypto.py                                        ║
║          Kriptografik Kimlik ve Dijital İmza Simülasyonu                 ║
╚══════════════════════════════════════════════════════════════════════════╝

AMAÇ:
  Gerçek dünyada her AI ajanının bir "özel anahtarı" (private key) olur.
  Bu anahtarla mesajları "imzalar". Karşı taraf bu imzayı doğrulayarak
  "Bu mesajı gerçekten o AI gönderdi" diyebilir.

  Biz burada gerçek kriptografiyi (ECDSA, secp256k1) değil,
  SHA-256 tabanlı bir simülasyon yapıyoruz. Mantık aynı!

GERÇEK HAYATTA:
  - Bitcoin/Ethereum: ECDSA (Elliptic Curve Digital Signature Algorithm)
  - Modern L3'ler:    BLS imzaları (daha verimli, birleştirilebilir)
"""

import hashlib
import uuid
import hmac
import json
from dataclasses import dataclass


# ─── Veri Modeli: Ajanın Kriptografik Kimliği ─────────────────────────────────
@dataclass
class AgentIdentity:
    """
    Her yapay zeka ajanının blockchain üzerindeki kimliği.
    
    agent_id   : UUID formatında benzersiz kimlik (örn: "a3f4-...")
    private_key: Gizli anahtar. Sadece bu ajan bilir. İmzalamada kullanılır.
    public_key : Herkese açık anahtar. Başkaları imzayı bu anahtarla doğrular.
    address    : Kısaltılmış public key. Cüzdan adresi gibi düşünün.
    """
    agent_id:    str
    private_key: str
    public_key:  str
    address:     str

    def __repr__(self):
        # Ekrana sadece kısa bilgileri göster, private_key'i GİZLE
        return f"<AgentIdentity id={self.agent_id[:8]}... addr={self.address}>"


# ─── Kimlik Üretici Fonksiyon ─────────────────────────────────────────────────
def generate_identity(agent_name: str) -> AgentIdentity:
    """
    Verilen isimden deterministik bir kriptografik kimlik üretir.
    
    NASIL ÇALIŞIR:
      1. Rastgele bir UUID oluşturur (private_key görevi görür).
      2. Bu UUID'yi SHA-256 ile hash'leyerek public_key türetir.
         (Gerçekte: private_key → eliptik eğri çarpımı → public_key)
      3. Public key'in ilk 20 byte'ını alarak kısa "adres" oluşturur.
         (Tıpkı Ethereum adresleri gibi: 0x + 40 hex karakter)
    
    Args:
        agent_name: İnsan tarafından okunabilir ajan ismi (loglarda görünür)
    
    Returns:
        AgentIdentity: Eksiksiz kriptografik kimlik
    """
    # Adım 1: Benzersiz private key üret
    private_key = str(uuid.uuid4()).replace("-", "")
    
    # Adım 2: SHA-256 ile public key türet (private_key + name karıştırılır)
    raw = f"{private_key}:{agent_name}".encode("utf-8")
    public_key = hashlib.sha256(raw).hexdigest()
    
    # Adım 3: Public key'in ilk 40 karakteri = cüzdan adresi
    address = f"0x{public_key[:40]}"
    
    # Adım 4: Ajanın benzersiz ID'si
    agent_id = str(uuid.uuid4())
    
    return AgentIdentity(
        agent_id=agent_id,
        private_key=private_key,
        public_key=public_key,
        address=address
    )


# ─── Dijital İmza Fonksiyonları ────────────────────────────────────────────────
def sign_message(private_key: str, message: dict) -> str:
    """
    Bir mesajı AI ajanının private key'i ile imzalar.
    
    MANTIK (Basitleştirilmiş):
      - HMAC-SHA256 kullanarak mesaj + private_key'den bir "parmak izi" üretir.
      - Bu parmak izi, o mesajın o ajanın onayından geçtiğini kanıtlar.
    
    GERÇEK HAYATTA:
      - Ethereum: eth_sign (private_key ile mesaj hash'ini imzalar)
      - Sonuç:    r, s, v değerlerinden oluşan 65-byte imza
    
    Args:
        private_key: Ajanın gizli anahtarı (sadece imzalayan bilir)
        message:     İmzalanacak veri (dict olarak gelir, JSON'a çevrilir)
    
    Returns:
        str: Hex formatında dijital imza
    """
    # Mesajı deterministik sıralamayla JSON string'e çevir
    message_str = json.dumps(message, sort_keys=True).encode("utf-8")
    
    # HMAC-SHA256: private_key ile mesajı "mühürle"
    signature = hmac.new(
        private_key.encode("utf-8"),
        message_str,
        hashlib.sha256
    ).hexdigest()
    
    return signature


def verify_signature(public_key: str, private_key: str, message: dict, signature: str) -> bool:
    """
    Bir imzanın gerçekten o ajana ait olup olmadığını doğrular.
    
    NOT: Gerçek sistemlerde bu işlem SADECE public_key ile yapılır.
    Biz simülasyon yaptığımız için private_key de gerekiyor.
    Gerçek ECDSA'da: imza + mesaj + public_key → doğrulama (private_key gerekmez!)
    
    Args:
        public_key:  İmzalayanın açık anahtarı (herkes bilir)
        private_key: Simülasyon için gerekli (gerçekte gerekmez)
        message:     Orijinal mesaj
        signature:   Doğrulanacak imza
    
    Returns:
        bool: True ise imza geçerli, False ise sahte/bozuk
    """
    # Beklenen imzayı yeniden hesapla
    expected_signature = sign_message(private_key, message)
    
    # Güvenli karşılaştırma (timing attack'a karşı)
    return hmac.compare_digest(expected_signature, signature)


# ─── Yardımcı: İşlem Hash'i Üretici ──────────────────────────────────────────
def compute_transaction_hash(tx_data: dict) -> str:
    """
    Bir işlemin (transaction) benzersiz hash'ini hesaplar.
    
    Bu hash, işlemin "parmak izi"dir. Verilerden biri değişirse
    hash tamamen farklılaşır → tahrifat anında tespit edilir.
    
    Örnek: Bitcoin/Ethereum'da her işlemin bir TXID (transaction ID) vardır.
    
    Args:
        tx_data: İşlem verisi (gönderen, alıcı, miktar, zaman damgası vb.)
    
    Returns:
        str: 64 karakterli hex hash (SHA-256)
    """
    tx_str = json.dumps(tx_data, sort_keys=True).encode("utf-8")
    return hashlib.sha256(tx_str).hexdigest()
