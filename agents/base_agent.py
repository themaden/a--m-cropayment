"""
╔══════════════════════════════════════════════════════════════════════════╗
║                    agents/base_agent.py                                  ║
║              Tüm AI Ajanlarının Ortak Temel Sınıfı                       ║
╚══════════════════════════════════════════════════════════════════════════╝

AMAÇ:
  Her AI ajanının sahip olması gereken ortak özellikleri tanımlar:
    - Kriptografik kimlik (dijital "pasaport")
    - Token cüzdanı (bakiye yönetimi)
    - İtibar/güven skoru
    - İşlem geçmişi kaydı
  
  Bu sınıf doğrudan kullanılmaz; DataBuyerAI ve DataSellerAI bu sınıfı
  "kalıtım" (inheritance) yoluyla genişletir.

GERÇEK DÜNYADA:
  Fetch.ai'nın uAgent framework'ü, AutoGen'in ConversableAgent sınıfı
  veya Langchain'in BaseAgent sınıfı bu konsepte çok benzer.
"""

import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional

from core.crypto import AgentIdentity, generate_identity


# ─── İtibar Skoru Modeli ─────────────────────────────────────────────────────
@dataclass
class ReputationScore:
    """
    Her AI ajanının "güvenilirlik puanı". Blockchain ekonomisinde
    geçmişi iyi olan ajanlar daha ucuz ve öncelikli hizmet alır.
    
    Bu sistem, insanlardaki "kredi skoru" veya Airbnb'deki "host puanı"
    mantığına benzer. Fark: tamamen on-chain, manipüle edilemez.
    
    successful_payments : Başarıyla tamamlanan ödemeler
    failed_payments     : Başarısız/reddedilen ödemeler
    total_transacted    : Toplam işlem hacmi (token cinsinden)
    score               : 0-100 arası normalize edilmiş puan
    """
    successful_payments: int   = 0
    failed_payments:     int   = 0
    total_transacted:    float = 0.0

    @property
    def score(self) -> float:
        """İtibar puanını hesaplar (0-100 arası)."""
        total = self.successful_payments + self.failed_payments
        if total == 0:
            return 50.0  # Yeni ajan: nötr puan
        # Başarı oranı + hacim bonusu
        success_rate  = (self.successful_payments / total) * 80
        volume_bonus  = min(self.total_transacted * 0.1, 20)  # Max 20 bonus
        return round(success_rate + volume_bonus, 2)

    @property
    def grade(self) -> str:
        """Puanı harf notuna çevirir."""
        s = self.score
        if s >= 90: return "A+ 🌟"
        if s >= 80: return "A  ✅"
        if s >= 70: return "B  👍"
        if s >= 60: return "C  😐"
        if s >= 50: return "D  ⚠️"
        return "F  ❌"


# ─── Temel AI Ajan Sınıfı ────────────────────────────────────────────────────
class BaseAgent:
    """
    Tüm AI ajanlarının atası. Ortak özellikleri ve davranışları tanımlar.
    
    Bir BaseAgent:
      - Kendi kriptografik kimliğine sahiptir (cüzdan gibi)
      - Token bakiyesi tutar
      - İtibar puanı biriktirir
      - Tüm işlemlerini kayıt altına alır
    """

    def __init__(self, name: str, initial_balance: float = 10.0):
        """
        Args:
            name:            Ajanın adı (loglarda görünür)
            initial_balance: Başlangıç token bakiyesi (varsayılan: 10 token)
        """
        # ── Temel Bilgiler ─────────────────────────────────────────────────
        self.name    = name
        self.role    = "BASE"    # Alt sınıflar bunu override eder

        # ── Kriptografik Kimlik ────────────────────────────────────────────
        # crypto.py'deki generate_identity() fonksiyonu çağrılır.
        # Her ajan doğduğunda benzersiz bir cüzdan adresi alır.
        self.identity: AgentIdentity = generate_identity(name)

        # ── Cüzdan ────────────────────────────────────────────────────────
        # Bakiye: Kanallar dışında tutulan "cep" para
        self.wallet_balance = initial_balance

        # ── İtibar Skoru ──────────────────────────────────────────────────
        self.reputation = ReputationScore()

        # ── İşlem Günlüğü ─────────────────────────────────────────────────
        # Her işlemin özeti burada birikir (debugging için)
        self.tx_log: List[Dict] = []

        # ── Oluşturma Zamanı ──────────────────────────────────────────────
        self.created_at = time.time()

        # ── Aktif Kanallar ────────────────────────────────────────────────
        # Bu ajanın şu an açık olduğu state channel'ların listesi
        self.active_channels: List[str] = []  # channel_id listesi

        print(f"\n🤖 Yeni Ajan Oluşturuldu: [{self.role}] {self.name}")
        print(f"   Adres   : {self.identity.address}")
        print(f"   Bakiye  : {self.wallet_balance:.4f} token")
        print(f"   İtibar  : {self.reputation.grade} ({self.reputation.score})")

    # ── Bakiye İşlemleri ───────────────────────────────────────────────────────
    def deposit(self, amount: float) -> bool:
        """
        Cüzdana token ekler (kanalı açmak için kullanılır).
        
        Args:
            amount: Eklenecek miktar
        Returns:
            bool: Başarılı mı?
        """
        if amount <= 0:
            return False
        self.wallet_balance += amount
        print(f"   💰 {self.name}: +{amount:.4f} token yatırıldı. Bakiye: {self.wallet_balance:.4f}")
        return True

    def withdraw(self, amount: float) -> bool:
        """
        Cüzdandan token çeker.
        
        Args:
            amount: Çekilecek miktar
        Returns:
            bool: Yeterli bakiye var mıydı?
        """
        if amount <= 0 or self.wallet_balance < amount:
            return False
        self.wallet_balance -= amount
        return True

    # ── İtibar Güncelleme ─────────────────────────────────────────────────────
    def record_success(self, amount: float):
        """Başarılı işlemi itibar sistemine kaydet."""
        self.reputation.successful_payments += 1
        self.reputation.total_transacted    += amount

    def record_failure(self):
        """Başarısız işlemi itibar sistemine kaydet."""
        self.reputation.failed_payments += 1

    # ── İşlem Günlüğü ─────────────────────────────────────────────────────────
    def log_transaction(self, tx_type: str, amount: float, counterpart: str, details: str = ""):
        """
        İşlemi ajan günlüğüne kaydeder.
        
        Args:
            tx_type:    "SEND" veya "RECEIVE"
            amount:     İşlem miktarı
            counterpart: Karşı tarafın adı
            details:    Ek açıklama
        """
        self.tx_log.append({
            "time":       time.strftime("%H:%M:%S"),
            "type":       tx_type,
            "amount":     amount,
            "with":       counterpart,
            "details":    details,
            "balance":    self.wallet_balance,
        })

    # ── Kimlik Özeti ──────────────────────────────────────────────────────────
    def get_profile(self) -> dict:
        """Ajanın profilini özet olarak döndürür."""
        return {
            "name":        self.name,
            "role":        self.role,
            "address":     self.identity.address,
            "balance":     self.wallet_balance,
            "reputation":  self.reputation.score,
            "grade":       self.reputation.grade,
            "tx_count":    self.reputation.successful_payments,
        }

    def __repr__(self):
        return (
            f"<{self.role} '{self.name}' | "
            f"addr={self.identity.address[:10]}... | "
            f"bal={self.wallet_balance:.4f} | "
            f"rep={self.reputation.grade}>"
        )
