"""
Culture Map Engine — KDDE Blueprint Section 7.

Translates Erin Meyer's The Culture Map and Hofstede's cultural dimensions into
actionable, personalised advice for Turkish students based on:
  - Destination country
  - MPQ-40 emotional_stability score  (Scale 1: Communication / feedback tolerance)
  - MPQ-40 social_initiative score    (Scale 3: Disagreeing / class participation)
  - conscientiousness score           (Scale 4: Scheduling / deadline culture)
  - MPQ-40 cultural_empathy score     (Scale 2: Persuasion / reasoning style)

The engine produces a CultureClashReport object that the report router embeds
directly into both Template A (student) and Template B (parent).

Country groupings follow the blueprint exactly:
  - Low-context / Direct:   Germany, Netherlands, Switzerland, Austria, Denmark
  - Mixed:                  USA, Canada, UK, Australia, France
  - High-context / Indirect: Japan, Singapore, Hong Kong
"""
from __future__ import annotations
from dataclasses import dataclass, field


# ─── Country → Culture Profile ────────────────────────────────────────────────

@dataclass
class CultureProfile:
    """Static cultural parameters for a destination country."""
    country: str
    communication_style: str      # "direct" | "sandwich" | "indirect"
    persuasion_style: str         # "principles_first" | "applications_first"
    hierarchy_style: str          # "egalitarian" | "hierarchical"
    scheduling_style: str         # "linear" | "flexible"
    feedback_title: str           # Short label for student report
    disagreeing_title: str
    scheduling_title: str


COUNTRY_PROFILES: dict[str, CultureProfile] = {
    "Germany": CultureProfile(
        country="Germany",
        communication_style="direct",
        persuasion_style="principles_first",
        hierarchy_style="egalitarian",
        scheduling_style="linear",
        feedback_title="Doğrudan & Tamamen Görev Odaklı",
        disagreeing_title="Eşitlikçi — Açık Tartışma Beklenir",
        scheduling_title="Keskin Doğrusal Zaman",
    ),
    "Netherlands": CultureProfile(
        country="Netherlands",
        communication_style="direct",
        persuasion_style="applications_first",
        hierarchy_style="egalitarian",
        scheduling_style="linear",
        feedback_title="Doğrudan & Keskin",
        disagreeing_title="Eşitlikçi — Profesörünüzle Tartışabilirsiniz",
        scheduling_title="Doğrusal Zaman — Dakiklik Kültürü",
    ),
    "Switzerland": CultureProfile(
        country="Switzerland",
        communication_style="direct",
        persuasion_style="principles_first",
        hierarchy_style="hierarchical",
        scheduling_style="linear",
        feedback_title="Doğrudan & Biçimsel",
        disagreeing_title="Hiyerarşik — Ama Yapısal Tartışmaya Açık",
        scheduling_title="Keskin Doğrusal Zaman",
    ),
    "Austria": CultureProfile(
        country="Austria",
        communication_style="direct",
        persuasion_style="principles_first",
        hierarchy_style="hierarchical",
        scheduling_style="linear",
        feedback_title="Doğrudan & Akademik",
        disagreeing_title="Orta Hiyerarşi",
        scheduling_title="Doğrusal Zaman",
    ),
    "Denmark": CultureProfile(
        country="Denmark",
        communication_style="direct",
        persuasion_style="applications_first",
        hierarchy_style="egalitarian",
        scheduling_style="linear",
        feedback_title="Doğrudan & Yapıcı",
        disagreeing_title="Çok Düz Hiyerarşi — İsme Hitap Standarttır",
        scheduling_title="Doğrusal Zaman",
    ),
    "USA": CultureProfile(
        country="USA",
        communication_style="sandwich",
        persuasion_style="applications_first",
        hierarchy_style="egalitarian",
        scheduling_style="flexible",
        feedback_title="Geri Bildirim Sandviçi (Compliment–Critique–Compliment)",
        disagreeing_title="Eşitlikçi — Sınıf Katılımı Notlandırılır",
        scheduling_title="Görece Esnek — Ama Son Teslim Tarihleri Kesin",
    ),
    "Canada": CultureProfile(
        country="Canada",
        communication_style="sandwich",
        persuasion_style="applications_first",
        hierarchy_style="egalitarian",
        scheduling_style="flexible",
        feedback_title="Kibarca Dolaylı Eleştiri",
        disagreeing_title="Eşitlikçi — Sınıf İçi Tartışma Aktif Beklenir",
        scheduling_title="Esnek Ama Son Tarih Ciddi",
    ),
    "UK": CultureProfile(
        country="UK",
        communication_style="sandwich",
        persuasion_style="applications_first",
        hierarchy_style="hierarchical",
        scheduling_style="flexible",
        feedback_title="İnce Eleştiri — Alt Metin Önemli",
        disagreeing_title="Orta Hiyerarşi — Kibar Muhalefet Kabul Görer",
        scheduling_title="Orta Düzey Doğrusal",
    ),
    "Australia": CultureProfile(
        country="Australia",
        communication_style="sandwich",
        persuasion_style="applications_first",
        hierarchy_style="egalitarian",
        scheduling_style="flexible",
        feedback_title="Rahat & Destekleyici",
        disagreeing_title="Düz Hiyerarşi — 'Mate' Kültürü",
        scheduling_title="Görece Esnek",
    ),
    "France": CultureProfile(
        country="France",
        communication_style="direct",
        persuasion_style="principles_first",
        hierarchy_style="hierarchical",
        scheduling_style="flexible",
        feedback_title="Eleştirel & Entelektüel",
        disagreeing_title="Hiyerarşik — Ama Fikir Tartışması Değerli",
        scheduling_title="Görece Esnek — Bürokrasi Yavaş",
    ),
    "Italy": CultureProfile(
        country="Italy",
        communication_style="sandwich",
        persuasion_style="principles_first",
        hierarchy_style="hierarchical",
        scheduling_style="flexible",
        feedback_title="İlişki Odaklı & Dolaylı",
        disagreeing_title="Hiyerarşik — Saygı Ön Planda",
        scheduling_title="Esnek — Bürokrasi Sabır Gerektirir",
    ),
    "Japan": CultureProfile(
        country="Japan",
        communication_style="indirect",
        persuasion_style="principles_first",
        hierarchy_style="hierarchical",
        scheduling_style="linear",
        feedback_title="Yüksek Bağlamlı — 'Havayı Oku'",
        disagreeing_title="Çok Hiyerarşik — Toplulukta Çatışmaktan Kaçın",
        scheduling_title="Dakiklik Kutsaldır",
    ),
    "Singapore": CultureProfile(
        country="Singapore",
        communication_style="indirect",
        persuasion_style="principles_first",
        hierarchy_style="hierarchical",
        scheduling_style="linear",
        feedback_title="Yüksek Bağlamlı — Alt Metin Kritik",
        disagreeing_title="Hiyerarşik — Wa (Uyum) Öncelikli",
        scheduling_title="Dakiklik Yüksek Öneme Sahip",
    ),
    "Hong Kong": CultureProfile(
        country="Hong Kong",
        communication_style="indirect",
        persuasion_style="applications_first",
        hierarchy_style="hierarchical",
        scheduling_style="linear",
        feedback_title="Yüksek Bağlamlı Ama İş Odaklı",
        disagreeing_title="Hiyerarşik — Görev Odaklı Topluluklarda Uyum",
        scheduling_title="Verimlilik Odaklı — Zaman = Para",
    ),
}

_DEFAULT_PROFILE = CultureProfile(
    country="Unknown",
    communication_style="sandwich",
    persuasion_style="applications_first",
    hierarchy_style="egalitarian",
    scheduling_style="flexible",
    feedback_title="Ülkeye Özgü Bilgi Mevcut Değil",
    disagreeing_title="—",
    scheduling_title="—",
)


# ─── Output dataclass ─────────────────────────────────────────────────────────

@dataclass
class CultureClashReport:
    """
    Personalised cultural clash analysis for one student × one destination country.
    All text is in Turkish, ready to embed in the student or parent report.
    """
    country: str

    # Scale 1 — Communication & Feedback
    communication_title: str
    communication_reality: str       # What professors actually do
    communication_risk: str          # Personal risk based on ES score
    communication_prescription: str  # Actionable advice

    # Scale 2 — Persuading (academic essay/assignment style)
    persuasion_reality: str
    persuasion_prescription: str

    # Scale 3 — Leading & Disagreeing (classroom participation)
    disagreeing_title: str
    disagreeing_reality: str
    disagreeing_risk: str
    disagreeing_prescription: str

    # Scale 4 — Scheduling (bureaucracy & city life)
    scheduling_title: str
    scheduling_reality: str
    scheduling_prescription: str

    # Summary flag
    overall_risk_level: str          # "LOW" | "MEDIUM" | "HIGH"
    overall_risk_tr: str             # Turkish label


def generate_culture_clash_report(
    country: str,
    emotional_stability: float,
    social_initiative: float,
    conscientiousness: float,
    cultural_empathy: float,
) -> CultureClashReport:
    """
    Generate a personalised cultural clash report for a student × destination.

    Parameters map directly to StudentVectorInput fields:
      emotional_stability   → MPQ-40 ES
      social_initiative     → MPQ-40 SI
      conscientiousness     → OFFPP-37
      cultural_empathy      → MPQ-40 CE
    """
    profile = COUNTRY_PROFILES.get(country, _DEFAULT_PROFILE)

    # ── Scale 1: Communication ─────────────────────────────────────────────────
    if profile.communication_style == "direct":
        comm_reality = (
            f"{country} üniversitelerinde geri bildirim tarzı tamamen görev odaklı ve "
            "doğrudandır. Bir profesör, seminerde 'Bu ödevdeki argümanlar tamamen "
            "mantıksız ve veriler yetersiz' gibi cümleler kurabilir — bu bir kişisel "
            "saldırı değil, akademik standart korumadır."
        )
        if emotional_stability < 50:
            comm_risk = (
                f"Duygusal Denge skorunuz {emotional_stability:.0f}/100 ile düşük "
                "seviyededir. Bu tür doğrudan eleştiriler altında kaygı ve içe kapanma "
                "yaşama riskiniz orta–yüksek seviyededir."
            )
            comm_rx = (
                f"Profesörün sert geri bildirimi size yönelik bir düşmanlık değil, "
                f"bilimsel standartları koruma sorumluluğudur. Eleştiriyi not alın, "
                "teşekkür edin, ve 24 saat sonra soğukkanlılıkla değerlendirin."
            )
        else:
            comm_risk = (
                f"Duygusal Denge skorunuz {emotional_stability:.0f}/100 ile iyi "
                "seviyededir — doğrudan eleştiriye genel olarak dayanıklısınız."
            )
            comm_rx = (
                "Doğrudan eleştirileri kişisel algılamama alışkanlığınızı sürdürün. "
                "Her geri bildirimi gelişim verisi olarak değerlendirin."
            )
    elif profile.communication_style == "sandwich":
        comm_reality = (
            f"{country} üniversitelerinde geri bildirim 'sandviç' yöntemiyle verilir: "
            "övgü–eleştiri–övgü. Örnek: 'Harika bir katılım, çok yaratıcı; fakat "
            "metodolojiyi baştan yazman gerekiyor — yine de tebrikler!' Türk öğrenciler "
            "bu yapıyı sıklıkla 'geçer not' olarak yanlış okur ve metodoloji uyarısını atlar."
        )
        comm_risk = (
            "'But / however / however' bağlaçlarından sonra gelen her cümle "
            "kritik bir yönlendirmedir — ne kadar kibarca sarılırsa sarılsın."
        )
        comm_rx = (
            "Geri bildirim aldığınızda 'but / however' sonrasını kırmızı kalem gibi "
            "işaretleyin ve 48 saat içinde düzeltme planı yapın."
        )
    else:  # indirect
        comm_reality = (
            f"{country} üniversitelerinde geri bildirim yüksek bağlamlı ve dolaylıdır. "
            "Profesör 'ilginç bir yaklaşım' diyorsa büyük olasılıkla metodolojinizin "
            "yeniden gözden geçirilmesi gerektiğini ima ediyor. Alt metni okuyun."
        )
        comm_risk = (
            "Açık eleştiri beklemek yerine, her yorumda 'ne söylemek isteniyor?' "
            "sorusunu sormayı alışkanlık haline getirin."
        )
        comm_rx = (
            "Ödev geri bildirimlerinde sizi en çok şaşırtan cümleleri ofis saatlerinde "
            "profesörünüze özel olarak sorun — grup ortamında açıklamalar nadiren verilir."
        )

    # ── Scale 2: Persuasion ────────────────────────────────────────────────────
    if profile.persuasion_style == "principles_first":
        pers_reality = (
            "Bu ülkedeki akademik yazı kültürü 'Önce İlkeler' (tümdengelim) yöntemini "
            "benimser. Ödevlerinizde önce felsefi arka plan, teorik çerçeve ve metodoloji "
            "kurulmalı; pratik örnekler ve vaka çalışmaları en son sunulmalıdır. "
            "Doğrudan vaka analiziyle başlamak 'yüzeysel' olarak değerlendirilir."
        )
        pers_rx = (
            "Her ödevinizi şu sırayla yapılandırın: (1) Teorik zemin, (2) Metodoloji, "
            "(3) Analiz, (4) Pratik örnek/vaka. Giriş paragrafınız somut bir olayla değil, "
            "temel argümanla başlamalıdır."
        )
    else:
        pers_reality = (
            "Bu ülkedeki akademik yazı kültürü 'Önce Uygulama' (tümevarım) yöntemini tercih "
            "eder. Okuyucu ilk paragraftan 'So what?' sorusunun yanıtını aramalıdır. "
            "Tez cümlesini ve sonucu öne çıkarın, detay teorileri arkaya bırakın."
        )
        pers_rx = (
            "Her ödevinizin ilk paragrafını yürütücü özet gibi yazın: ana tezi ve "
            "temel bulguyu hemen sunun. Teorik altyapıyı 2. bölüme taşıyın."
        )

    # ── Scale 3: Leading & Disagreeing ────────────────────────────────────────
    if profile.hierarchy_style == "egalitarian":
        dis_reality = (
            f"{country} üniversitelerinde hiyerarşi son derece yatıktır. "
            "Profesörlerinizi isimleriyle çağırmak standarttır, sınıfta profesörün "
            "teorisini çürütmek ise doğrudan katılım puanı getirir."
        )
        if social_initiative < 50:
            dis_risk = (
                f"Sosyal İnisiyatif skorunuz {social_initiative:.0f}/100 ile düşük "
                "seviyededir. Türk eğitim kültüründeki saygı anlayışıyla sessiz kalmak, "
                f"{country}'da ilgisizlik olarak yorumlanır ve GPA'nızı doğrudan etkiler."
            )
            dis_rx = (
                "Her derste en az bir kez söz alın — yanlış cevap vermek susup kalmaktan "
                "iyidir. 'Devil's advocate' rolü üstlenerek ('Ben burada farklı bir açıdan '...) "
                "fikir önermeye başlayabilirsiniz."
            )
        else:
            dis_risk = (
                f"Sosyal İnisiyatif skorunuz {social_initiative:.0f}/100 ile iyi "
                "seviyededir. Sınıf ortamına uyum sağlamanız görece kolay olacaktır."
            )
            dis_rx = (
                "Aktif katılım alışkanlığınızı sürdürün. İlk haftadan itibaren profesörünüzle "
                "ofis saatlerinde tanışın — bu küçük adım akademik ilişkinizi güçlendirir."
            )
    else:
        dis_reality = (
            f"{country} kültüründe hiyerarşi ve toplumsal uyum ön plandadır. "
            "Grup ödevlerinde veya sınıfta başkasının fikrini doğrudan çürütmek, "
            "topluluk önünde profesörü sorgulamak sosyal sürtüşme yaratır."
        )
        dis_risk = (
            "Fikir farklılıklarınızı asla grup ortamında ani ve doğrudan ifade etmeyin. "
            "Bu, ilişkilere zarar verir ve akademik değerlendirmenizi olumsuz etkiler."
        )
        dis_rx = (
            "Eleştirilerinizi 'devil's advocate' rolüyle veya ders sonrasında özel "
            "olarak profesörünüze iletin. 'Bu konuyu daha iyi anlamak için farklı bir "
            "perspektif paylaşabilir miyim?' gibi açılış cümleleri kullanın."
        )

    # ── Scale 4: Scheduling ────────────────────────────────────────────────────
    if profile.scheduling_style == "linear":
        sched_reality = (
            f"{country}'da zaman bir bütçedir. Vize randevuları, belediye kayıt işlemleri "
            "ve ders kayıt tarihleri saniyesi saniyesine işler. Göçmenlik bürosuna "
            "(Ausländerbehörde / ICA / etc.) 2 dakika geç gitmek veya eksik evrak "
            "taşımak başvurunuzun reddedilmesi anlamına gelebilir."
        )
        if conscientiousness < 50:
            sched_rx = (
                "Öz-disiplin skorunuz orta altında. Tüm resmi randevularınız için "
                "15 dakika erkenden gidin, belge listenizi 3 gün önceden kontrol edin "
                "ve takvim hatırlatıcıları kurun."
            )
        else:
            sched_rx = (
                "Zaman yönetimi gücünüzü bu kültürde kullanın. "
                "Tüm resmi süreçler için dijital takip listesi tutun ve "
                "son başvuru tarihlerini 1 hafta erkene alın."
            )
    else:
        sched_reality = (
            f"{country}'da zaman algısı görece esnektir — ancak akademik son teslim "
            "tarihleri ve resmi başvuru dönemleri bu esnekliğin dışındadır. "
            "Üniversite bürokrasisinde gecikme normaldir; sabırlı ve takipçi olun."
        )
        sched_rx = (
            "Akademik takvimi okulun resmi web sitesinden takip edin. "
            "Bürokratik süreçler (vize, yurt kaydı) için tahmini süreden 3 hafta "
            "fazlasını hesap edin."
        )

    # ── Overall risk level ────────────────────────────────────────────────────
    risk_score = 0
    if emotional_stability < 40:  risk_score += 2
    elif emotional_stability < 55: risk_score += 1
    if social_initiative < 40:    risk_score += 2
    elif social_initiative < 55:  risk_score += 1
    if cultural_empathy < 40:     risk_score += 1

    if risk_score >= 4:
        risk_level, risk_tr = "HIGH",   "Yüksek Uyum Riski"
    elif risk_score >= 2:
        risk_level, risk_tr = "MEDIUM", "Orta Uyum Riski"
    else:
        risk_level, risk_tr = "LOW",    "Düşük Uyum Riski"

    return CultureClashReport(
        country=country,
        communication_title=profile.feedback_title,
        communication_reality=comm_reality,
        communication_risk=comm_risk,
        communication_prescription=comm_rx,
        persuasion_reality=pers_reality,
        persuasion_prescription=pers_rx,
        disagreeing_title=profile.disagreeing_title,
        disagreeing_reality=dis_reality,
        disagreeing_risk=dis_risk,
        disagreeing_prescription=dis_rx,
        scheduling_title=profile.scheduling_title,
        scheduling_reality=sched_reality,
        scheduling_prescription=sched_rx,
        overall_risk_level=risk_level,
        overall_risk_tr=risk_tr,
    )
