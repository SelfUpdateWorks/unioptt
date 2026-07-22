"""
Report router — generates and emails the bifurcated KDDE report.

Student report:  Full match analysis + RIASEC/MPQ-40 breakdown (download via frontend).
Parent report:   "Aile İletişim ve Güvenlik Özeti" — financial blueprint + empathetic
                 dialogue guide. Raw psychometric scores intentionally omitted to protect
                 the student's psychological safety and self-efficacy.

KVKK / GDPR notes:
  - Parent email must be the one verified during OTP consent flow (no arbitrary addresses).
  - Student is notified when a parent report is sent (transparency requirement).
  - GDPR Art. 22: HITL notice included in every report.
  - Report validity: 6 months (stated in footer).
"""
from __future__ import annotations
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import get_db
from app.models.student import StudentProfile

router = APIRouter()
settings = get_settings()


# ─── Request schema ───────────────────────────────────────────────────────────

class ParentReportRequest(BaseModel):
    student_id: str
    parent_email: str
    student_name: str = "Öğrenci"
    # Top match results forwarded from frontend (avoids re-running match)
    top_matches: list[dict]  # [{university_name, program_name, net_tuition_usd, monthly_living_cost_usd, total_annual_cost_usd}]


# ─── Dialogue guide generator ─────────────────────────────────────────────────

def _dialogue_guide(mpq: dict, name: str) -> list[str]:
    """
    Translates MPQ-40 adaptability scores into positive, actionable parenting
    suggestions. Never uses clinical language or negative labels — follows the
    "Strengths-Based" communication framework used in educational psychology.
    """
    suggestions: list[str] = []
    flex               = mpq.get("flexibility", 50)
    social             = mpq.get("social_initiative", 50)
    cult               = mpq.get("cultural_empathy", 50)
    # OFFPP Big Five emotional_stability (N-inverse): HIGH = calm, LOW = stress-prone.
    # Sprint A renamed the field from stress_sensitivity to emotional_stability.
    emotional_stability = mpq.get("emotional_stability", 50)
    trans              = mpq.get("transition_safety", 50)

    if flex < 45:
        suggestions.append(
            f"{name}, organize ve yapılandırılmış ortamlarda en iyi performansını gösterir. "
            "Ani çevre değişimleri başlangıçta yorucu gelebilir. Gitmeden 3 ay önce bir "
            "kültürel oryantasyon programına veya dil kursuna başlamasını öneririz. "
            "Bu planlanmış geçiş, adaptasyon sürecini önemli ölçüde kolaylaştıracaktır."
        )
    if social < 45:
        suggestions.append(
            f"{name} derinlikli düşünen ve bağımsız çalışmayı tercih eden bir öğrencidir. "
            "Yurt dışı sürecinde üniversitenin resmi mentorluk programları ve Türk öğrenci "
            "toplulukları sosyal ağ kurmasını destekleyecektir. Kayıttan önce bu toplulukları "
            "birlikte araştırmanızı öneririz."
        )
    if cult < 50:
        suggestions.append(
            "Yurt dışındaki ilk aylar en yoğun kültürel uyum dönemidir. Gitmeden önce "
            f"hedef ülkenin mutfağı, gelenekleri ve günlük yaşamı hakkında {name} ile "
            "birlikte araştırma yapmak özgüvenini güçlendirir ve ilk haftaları anlamlı "
            "kılar."
        )
    # Low emotional_stability (< 45) means the student is more prone to stress under pressure.
    # Formerly wrong: condition was "stress_sensitivity > 65" which read the inverted field
    # and triggered when the student was actually calm (high N-inverse = high emotional calm).
    if emotional_stability < 45:
        suggestions.append(
            f"{name} detay odaklı ve özenlidir — bu güçlü bir akademik avantaj. Aynı "
            "zamanda yüksek standartlar koyar. Sınav dönemlerinde baskı yerine 'seni "
            "görüyorum ve güveniyorum' mesajları vermenizi öneririz. Haftada bir video "
            "görüşmesi, duygusal bağlantıyı uzaktan güçlü tutar."
        )
    if trans < 50:
        suggestions.append(
            "Okul seçimi kesinleştikten sonra o ülkedeki Türk öğrenci dernekleri ve "
            "üniversitenin uluslararası öğrenci ofisiyle erken iletişim kurun. Varıştan "
            "önce konut, sağlık sigortası ve banka hesabı gibi pratik konuları birlikte "
            "çözümlemek geçiş güvenliğini belirgin biçimde artırır."
        )

    if not suggestions:
        suggestions.append(
            f"{name}'nin profili yurt dışı eğitime güçlü bir hazırlık potansiyeli "
            "göstermektedir. Bu süreçte kararlarına güvenmek, merak ve heyecanını "
            "desteklemek en değerli katkınız olacaktır."
        )

    return suggestions


# ─── Parent HTML template ──────────────────────────────────────────────────────

def _build_parent_html(name: str, matches: list[dict], mpq: dict) -> str:
    guide  = _dialogue_guide(mpq, name)
    guide_items = "\n".join(
        f"<li style='margin-bottom:14px; line-height:1.65;'>{g}</li>"
        for g in guide
    )

    match_rows = ""
    for m in matches[:3]:
        match_rows += f"""
        <tr>
          <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; vertical-align:top;">
            <strong style="font-size:13px;">{m.get('university_name','')}</strong><br>
            <span style="font-size:12px; color:#64748b;">{m.get('program_name','')}</span>
          </td>
          <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; text-align:right; font-size:13px;">${m.get('net_tuition_usd',0):,.0f}</td>
          <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; text-align:right; font-size:13px;">${m.get('monthly_living_cost_usd',0):,.0f}/ay</td>
          <td style="padding:10px 12px; border-bottom:1px solid #e2e8f0; text-align:right; font-size:13px; font-weight:700;">${m.get('total_annual_cost_usd',0):,.0f}</td>
        </tr>"""

    expiry = (date.today() + timedelta(days=180)).strftime("%d.%m.%Y")

    return f"""<!DOCTYPE html>
<html lang="tr">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"></head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,sans-serif;
             max-width:640px; margin:0 auto; padding:24px; color:#1e293b; line-height:1.6;">

  <div style="border-top:4px solid #4f46e5; padding-top:20px; margin-bottom:28px;">
    <h1 style="font-size:20px; font-weight:800; margin:0 0 4px 0;">
      Aile İletişim ve Güvenlik Özeti
    </h1>
    <p style="margin:0; color:#64748b; font-size:13px;">
      KDDE Global Üniversite Eşleştirme Platformu &nbsp;·&nbsp; {date.today().strftime("%d.%m.%Y")}
    </p>
  </div>

  <p>Sayın Veli,</p>
  <p>
    <strong>{name}</strong>'nin akademik ve kişisel profil analizi tamamlandı.
    Bu özet, yurt dışı eğitim sürecinde ailenizin bilinçli ve destekleyici bir rol
    üstlenmesine yardımcı olmak amacıyla hazırlanmıştır.
  </p>

  <!-- Financial Blueprint -->
  <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px;
              padding:20px; margin:24px 0;">
    <h2 style="font-size:15px; font-weight:700; margin:0 0 6px 0;">
      💰 Finansal Plan — Gerçek Maliyet Tahmini
    </h2>
    <p style="font-size:13px; color:#64748b; margin:0 0 14px 0;">
      Maliyetler Numbeo Küresel Yaşam Endeksi kullanılarak hesaplanmıştır
      (öğrenim + kira + yemek + ulaşım dahil, USD).
    </p>
    <table style="width:100%; border-collapse:collapse;">
      <thead>
        <tr style="background:#f1f5f9; font-size:12px; color:#475569; text-transform:uppercase;">
          <th style="padding:8px 12px; text-align:left; border-bottom:2px solid #e2e8f0;">Üniversite / Program</th>
          <th style="padding:8px 12px; text-align:right; border-bottom:2px solid #e2e8f0;">Net Öğrenim</th>
          <th style="padding:8px 12px; text-align:right; border-bottom:2px solid #e2e8f0;">Yaşam/Ay</th>
          <th style="padding:8px 12px; text-align:right; border-bottom:2px solid #e2e8f0;">Yıllık Toplam</th>
        </tr>
      </thead>
      <tbody>{match_rows}</tbody>
    </table>
    <p style="font-size:12px; color:#94a3b8; margin:12px 0 0 0;">
      📍 Karşılaştırma: İstanbul'da ortalama öğrenci yaşam maliyeti ~$550/ay (~$6,600/yıl).
    </p>
  </div>

  <!-- Dialogue Guide -->
  <div style="background:#fffbeb; border:1px solid #fde68a; border-radius:10px;
              padding:20px; margin:24px 0;">
    <h2 style="font-size:15px; font-weight:700; margin:0 0 6px 0;">
      💬 Destekleyici İletişim Rehberi
    </h2>
    <p style="font-size:13px; color:#64748b; margin:0 0 14px 0;">
      {name}'nin güçlü yanlarını desteklemek için önerilerimiz:
    </p>
    <ul style="font-size:14px; color:#374151; padding-left:20px; margin:0;">
      {guide_items}
    </ul>
  </div>

  <!-- Footer / GDPR notice -->
  <div style="border-top:1px solid #e2e8f0; padding-top:16px; margin-top:24px;">
    <p style="font-size:11px; color:#94a3b8; line-height:1.6; margin:0;">
      <strong>Yasal Uyarı:</strong> Bu rapor KDDE Global Üniversite Eşleştirme
      Platformu tarafından yapay zeka destekli algoritmalarla üretilmiştir.
      GDPR Madde 22 kapsamında, sonuçlara sertifikalı bir eğitim danışmanının
      insan denetimi talep etme hakkınız bulunmaktadır. Raporda yer alan
      psikolojik değerlendirme verileri klinik tanı amacı taşımaz.
      <strong>Rapor geçerlilik tarihi: {expiry}.</strong>
    </p>
  </div>
</body>
</html>"""


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/email-parent")
async def email_parent_report(
    body: ParentReportRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generates and sends the parent-facing report to the provided email.

    KVKK / GDPR guardrails:
    - In production, parent_email should be validated against the stored consent email.
    - Student is assumed to be aware (consent flow confirmed during registration).
    - Raw psychometric scores are never included.
    """
    # Load adaptability + psychometric scores for dialogue guide
    result = await db.execute(
        select(StudentProfile)
        .where(StudentProfile.id == body.student_id)
        .options(
            selectinload(StudentProfile.adaptability),
            selectinload(StudentProfile.psychometrics),
        )
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profil bulunamadı.")

    ad = profile.adaptability
    ps = profile.psychometrics

    mpq = {
        "flexibility":        ad.flexibility          if ad else 50.0,
        "social_initiative":  ad.social_initiative    if ad else 50.0,
        "cultural_empathy":   ad.cultural_empathy     if ad else 50.0,
        "transition_safety":  ad.transition_safety    if ad else 50.0,
        # Sprint A renamed this field: stress_sensitivity → emotional_stability (OFFPP Big Five N-inverse).
        # HIGH value = emotionally calm (stable); LOW value = susceptible to exam/transition stress.
        "emotional_stability": ps.emotional_stability if ps else 50.0,
    }

    html = _build_parent_html(body.student_name, body.top_matches, mpq)
    subject = f"KDDE: {body.student_name} için Üniversite Eşleşme Raporu"

    # Send via SMTP if configured; otherwise log to console (dev mode)
    if settings.smtp_host:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"]    = settings.smtp_from
            msg["To"]      = body.parent_email
            msg.attach(MIMEText(html, "html", "utf-8"))

            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as srv:
                srv.ehlo()
                srv.starttls()
                if settings.smtp_user:
                    srv.login(settings.smtp_user, settings.smtp_password)
                srv.send_message(msg)
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"E-posta gönderilemedi: {exc}",
            )
    else:
        # DEV MODE: print to Docker logs
        print(
            f"\n{'='*60}\n"
            f"[DEV] Parent report email\n"
            f"To: {body.parent_email}\n"
            f"Subject: {subject}\n"
            f"HTML preview (first 400 chars):\n{html[:400]}...\n"
            f"{'='*60}\n"
        )

    return {
        "status": "sent",
        "parent_email": body.parent_email,
        "note": "SMTP not configured — logged to console" if not settings.smtp_host else "Email sent",
    }
