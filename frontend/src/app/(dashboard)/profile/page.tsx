"use client";
import { useState, useEffect } from "react";
import { profileApi } from "@/lib/api";
import { invalidateMatchCache } from "@/lib/results-context";
import type { StudentVectorInput } from "@/lib/types";
import { track, usePageTime } from "@/lib/analytics";

// ─── Static data ─────────────────────────────────────────────────────────────

const HIGH_SCHOOLS = [
  { name: "Özel Alman Lisesi (İstanbul)", curriculum: "ABITUR" },
  { name: "İstanbul Lisesi (İstanbul Erkek Lisesi)", curriculum: "ABITUR" },
  { name: "IELEV Private High School", curriculum: "GIB" },
  { name: "Robert College of Istanbul", curriculum: "AP5_TRACK" },
  { name: "Üsküdar American Academy (UAA)", curriculum: "IB" },
  { name: "Koç School", curriculum: "IB" },
  { name: "Hisar School", curriculum: "AP5_TRACK" },
  { name: "Lycée Français Pierre Loti", curriculum: "FRENCH_BAC_AEFE" },
  { name: "Lycée Français Charles de Gaulle (Ankara)", curriculum: "FRENCH_BAC_AEFE" },
  // LabelFrancÉducation schools (labelfranceducation.fr, read 18 Dec 2026).
  // They award the Turkish diploma; names must match backend high_schools_turkey.json.
  { name: "Lycée Galatasaray", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Notre Dame de Sion", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Saint Benoît Fransız Lisesi", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Saint-Joseph Fransız Lisesi", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Saint Michel Fransız Lisesi", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Sainte Pulchérie Fransız Lisesi", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Saint-Joseph Fransız Lisesi (İzmir)", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Tevfik Fikret Lisesi (Ankara)", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Tevfik Fikret Lisesi (İzmir)", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Küçük Prens Okulları", curriculum: "FRENCH_BAC_BILATERAL" },
  { name: "Cağaloğlu Anadolu Lisesi", curriculum: "DSD_TRACK" },
  { name: "Kabataş Erkek Lisesi", curriculum: "DSD_TRACK" },
  { name: "Kartal Anadolu Lisesi", curriculum: "DSD_TRACK" },
  // Added 18 Dec 2026 after fact-checking an outside list; sources in each JSON record's `verification`.
  { name: "Özel Sankt Georg Avusturya Lisesi", curriculum: "MATURA" },
  { name: "Özel Bahçelievler Anadolu Lisesi (DSD)", curriculum: "DSD_TRACK" },
  { name: "İtalyan Lisesi (Istituti Medi Italiani)", curriculum: "STANDARD_YKS" },
  { name: "Özel Galileo Galilei İtalyan Lisesi", curriculum: "STANDARD_YKS" },
  // IB Diploma Programme schools (DP is optional there; see the hint under Müfredat Tipi).
  { name: "Aka Koleji", curriculum: "IB" },
  { name: "Anka Bilim Koleji", curriculum: "IB" },
  { name: "Ankara ABC Okulları", curriculum: "IB" },
  { name: "Ankara Türk Telekom Sosyal Bilimler Lisesi", curriculum: "IB" },
  { name: "Arı Özel Anadolu Lisesi", curriculum: "IB" },
  { name: "BJK Kabataş Vakfı Özel Anadolu Lisesi", curriculum: "IB" },
  { name: "Balıkesir Açı Koleji", curriculum: "IB" },
  { name: "Beşiktaş Sakıp Sabancı Anadolu Lisesi", curriculum: "IB" },
  { name: "Bilkent Erzurum Laboratuvar Lisesi", curriculum: "IB" },
  { name: "ENKA Okulları", curriculum: "IB" },
  { name: "Eskişehir Gelişim Okulları", curriculum: "IB" },
  { name: "Eyüboğlu Eğitim Kurumları", curriculum: "IB" },
  { name: "FMV Işık Okulları", curriculum: "IB" },
  { name: "Gazi Üniversitesi Vakfı Özel Anadolu Lisesi", curriculum: "IB" },
  { name: "Gaziantep Kolej Vakfı Cemil Alevli Koleji", curriculum: "IB" },
  { name: "Gökkuşağı Koleji", curriculum: "IB" },
  { name: "Hüseyin Avni Sözen Anadolu Lisesi", curriculum: "IB" },
  { name: "Irmak Okulları", curriculum: "IB" },
  { name: "Işıkkent Eğitim Kampüsü (Anadolu Lisesi)", curriculum: "IB" },
  { name: "Kartal Anadolu İmam Hatip Lisesi", curriculum: "IB" },
  { name: "Kültür 2000 Koleji", curriculum: "IB" },
  { name: "MBA Okulları Ataşehir", curriculum: "IB" },
  { name: "MEF Lisesi (Ulus)", curriculum: "IB" },
  { name: "Marmara Eğitim Kurumları", curriculum: "IB" },
  { name: "Maya Okulları Antalya", curriculum: "IB" },
  { name: "NUN Okulları", curriculum: "IB" },
  { name: "Nesibe Aydın Eğitim Kurumları", curriculum: "IB" },
  { name: "Nilüfer Anadolu İmam Hatip Lisesi", curriculum: "IB" },
  { name: "Prof. Dr. Mümtaz Turhan Sosyal Bilimler Lisesi", curriculum: "IB" },
  { name: "TED Ankara Koleji Vakfı Özel Lisesi", curriculum: "IB" },
  { name: "TED Bursa Koleji", curriculum: "IB" },
  { name: "TED Üsküdar Koleji", curriculum: "IB" },
  { name: "Tenzile Erdoğan Kız Anadolu İmam Hatip Lisesi", curriculum: "IB" },
  { name: "Terakki Vakfı Okulları", curriculum: "IB" },
  { name: "Vefa Lisesi", curriculum: "IB" },
  { name: "Yeni Yol Okulları", curriculum: "IB" },
  { name: "Yeşilköy Anadolu Lisesi", curriculum: "IB" },
  { name: "Yüce Okulları", curriculum: "IB" },
  { name: "Zafer Koleji", curriculum: "IB" },
  { name: "Çakır Okulları", curriculum: "IB" },
  { name: "Çemberlitaş Anadolu Lisesi", curriculum: "IB" },
  { name: "Özel ALEV Lisesi", curriculum: "IB" },
  { name: "Özel ALKEV Lisesi", curriculum: "IB" },
  { name: "Özel Acarkent Doğa Anadolu Lisesi", curriculum: "IB" },
  { name: "Özel Antalya Toplum Koleji Anadolu Lisesi", curriculum: "IB" },
  { name: "Özel BIS Anadolu Lisesi", curriculum: "IB" },
  { name: "Özel Bilkent Lisesi", curriculum: "IB" },
  { name: "Özel Kocaeli Bahçeşehir Anadolu Lisesi", curriculum: "IB" },
  { name: "Özel SEV Amerikan Koleji", curriculum: "IB" },
  { name: "Özel Sezin Okulu", curriculum: "IB" },
  { name: "Özel Tarsus Amerikan Koleji (TAC)", curriculum: "IB" },
  { name: "Özel İstanbul Akademik Sistem Okulları", curriculum: "IB" },
  { name: "Özel İzmir Amerikan Koleji (ACI)", curriculum: "IB" },
  { name: "İSTEK Okulları", curriculum: "IB" },
  { name: "İTÜ Geliştirme Vakfı Özel Ekrem Elginkan Lisesi", curriculum: "IB" },
  { name: "Diğer Anadolu / Fen / Sosyal Bilimler Lisesi", curriculum: "STANDARD_YKS" },
  { name: "Diğer Özel Lise", curriculum: "STANDARD_YKS" },
];

const CURRICULUM_LABELS: Record<string, string> = {
  STANDARD_YKS: "Standart YKS (Türk Devlet / Özel)",
  VOCATIONAL_YKS: "Meslek Lisesi / Mesleki YKS",
  ABITUR: "Alman Abitur",
  AP5_TRACK: "Amerikan AP Programı (5 AP Sınavı)",
  GIB: "GIB — Karma Dilli Uluslararası Bakalorya",
  FRENCH_BAC_AEFE: "Fransız Bakaloryası (AEFE Akreditasyonlu)",
  FRENCH_BAC_BILATERAL: "Fransızca Eğitim / LabelFrancÉducation (Türk diploması)",
  DSD_TRACK: "DSD II (Alman Dil Diploması)",
  MATURA: "Avusturya / İsviçre Maturası",
  IB: "Uluslararası Bakalorya (IB)",
};

const LANGUAGES = [
  { code: "TR", label: "Türkçe" }, { code: "EN", label: "İngilizce" },
  { code: "DE", label: "Almanca" }, { code: "FR", label: "Fransızca" },
  { code: "IT", label: "İtalyanca" }, { code: "ES", label: "İspanyolca" },
  { code: "AR", label: "Arapça" }, { code: "JA", label: "Japonca" },
];
const CEFR = ["A1", "A2", "B1", "B2", "C1", "C2"];

// The language a curriculum teaches in, beyond Turkish. Used only to *ask*
// for that language's level when the student has not entered it — never to
// fill one in. A student from Saint Michel who listed only English was shown
// no sign that her French counted, and had no prompt to record it.
// `lower` carries the locative suffix too ("Fransızca'da", "İngilizce'de"):
// String.toLowerCase() turns "İ" into "i̇" with a combining dot, and the
// suffix follows vowel harmony, so neither can be generated from the label.
// English added 19 December 2026: a Hisar graduate who left English out got
// no prompt, and every English-taught programme was closed to them.
const SCHOOL_LANGUAGE: Record<string, { code: string; label: string; lower: string }> = {
  FRENCH_BAC_AEFE:      { code: "FR", label: "Fransızca", lower: "Fransızca da" },
  FRENCH_AEFE:          { code: "FR", label: "Fransızca", lower: "Fransızca da" },
  FRENCH_BAC_BILATERAL: { code: "FR", label: "Fransızca", lower: "Fransızca da" },
  ABITUR:               { code: "DE", label: "Almanca",   lower: "Almanca da" },
  ABITUR_GERMAN:        { code: "DE", label: "Almanca",   lower: "Almanca da" },
  GIB:                  { code: "DE", label: "Almanca",   lower: "Almanca da" },
  GIB_MIXED_IB:         { code: "DE", label: "Almanca",   lower: "Almanca da" },
  DSD_TRACK:            { code: "DE", label: "Almanca",   lower: "Almanca da" },
  MATURA:               { code: "DE", label: "Almanca",   lower: "Almanca da" },
  AP_AMERICAN:          { code: "EN", label: "İngilizce", lower: "İngilizce de" },
  AP5_TRACK:            { code: "EN", label: "İngilizce", lower: "İngilizce de" },
  IB:                   { code: "EN", label: "İngilizce", lower: "İngilizce de" },
  IB_DIPLOMA:           { code: "EN", label: "İngilizce", lower: "İngilizce de" },
};

// ISO alpha-2 country codes with Turkish labels
const COUNTRIES = [
  { code: "TR", label: "Türkiye" },
  { code: "DE", label: "Almanya" },
  { code: "US", label: "ABD" },
  { code: "GB", label: "Birleşik Krallık" },
  { code: "CA", label: "Kanada" },
  { code: "AU", label: "Avustralya" },
  { code: "FR", label: "Fransa" },
  { code: "IT", label: "İtalya" },
  { code: "NL", label: "Hollanda" },
  { code: "BE", label: "Belçika" },
  { code: "AT", label: "Avusturya" },
  { code: "CH", label: "İsviçre" },
  { code: "DK", label: "Danimarka" },
  { code: "SE", label: "İsveç" },
  { code: "FI", label: "Finlandiya" },
  { code: "IE", label: "İrlanda" },
  { code: "ES", label: "İspanya" },
  { code: "PT", label: "Portekiz" },
  { code: "PL", label: "Polonya" },
  { code: "SG", label: "Singapur" },
  { code: "JP", label: "Japonya" },
  { code: "HK", label: "Hong Kong" },
  { code: "AZ", label: "Azerbaycan" },
  { code: "GR", label: "Yunanistan" },
  { code: "CY", label: "Kıbrıs" },
  { code: "BG", label: "Bulgaristan" },
  { code: "RO", label: "Romanya" },
];

// Turkish display label → English canonical key (must match matching.py stem_subjects)
const SUBJECT_EN_KEY: Record<string, string> = {
  "Matematik":               "Math",
  "Fizik":                   "Physics",
  "Kimya":                   "Chemistry",
  "Biyoloji":                "Biology",
  "Bilişim / Programlama":   "Computer Science",
  "Tarih / Sosyal Bilimler": "Social Sciences",
  "Türk Dili ve Edebiyatı":  "Turkish Literature",
  "Felsefe":                 "Philosophy",
  "Ekonomi":                 "Economics",
};

// Reverse map: English canonical key → Turkish display label (for loading saved data back into form)
const EN_KEY_SUBJECT: Record<string, string> = Object.fromEntries(
  Object.entries(SUBJECT_EN_KEY).map(([tr, en]) => [en, tr])
);

// Subjects visible per high-school track (Turkish YKS tracks)
const SUBJECTS_BY_TRACK: Record<string, string[]> = {
  sayisal: ["Matematik", "Fizik", "Kimya", "Biyoloji", "Bilişim / Programlama"],
  ea:      ["Matematik", "Türk Dili ve Edebiyatı", "Tarih / Sosyal Bilimler", "Biyoloji", "Ekonomi"],
  sozel:   ["Türk Dili ve Edebiyatı", "Tarih / Sosyal Bilimler", "Felsefe", "Ekonomi"],
  dil:     ["Türk Dili ve Edebiyatı", "Tarih / Sosyal Bilimler", "Felsefe"],
  // Empty / unset → show all
  "":      ["Matematik", "Fizik", "Kimya", "Biyoloji", "Bilişim / Programlama",
             "Tarih / Sosyal Bilimler", "Türk Dili ve Edebiyatı", "Felsefe", "Ekonomi"],
};

const CAREER_VALUES = [
  { key: "impact", label: "Topluma etki yaratmak", emoji: "🌍" },
  { key: "income", label: "Yüksek gelir", emoji: "💰" },
  { key: "creativity", label: "Yaratıcılık ve yenilik", emoji: "🎨" },
  { key: "prestige", label: "Prestij ve tanınırlık", emoji: "🏆" },
  { key: "stability", label: "İş güvencesi ve istikrar", emoji: "⚓" },
  { key: "autonomy", label: "Bağımsız çalışma", emoji: "🦅" },
  { key: "growth", label: "Sürekli öğrenme ve gelişim", emoji: "📈" },
  { key: "helping", label: "İnsanlara doğrudan yardım etmek", emoji: "🤝" },
];

const SECONDARY_INTERESTS = [
  { key: "design", label: "Tasarım", emoji: "✏️" },
  { key: "psychology", label: "Psikoloji", emoji: "🧠" },
  { key: "sustainability", label: "Sürdürülebilirlik", emoji: "🌱" },
  { key: "politics", label: "Siyaset & Uluslararası İlişkiler", emoji: "🏛️" },
  { key: "economics", label: "Ekonomi", emoji: "📊" },
  { key: "arts_culture", label: "Sanat & Kültür", emoji: "🎭" },
  { key: "science_research", label: "Bilim & Araştırma", emoji: "🔬" },
  { key: "entrepreneurship", label: "Girişimcilik", emoji: "🚀" },
  { key: "media", label: "Medya & İletişim", emoji: "📡" },
  { key: "health", label: "Sağlık & Tıp", emoji: "🏥" },
  { key: "law", label: "Hukuk", emoji: "⚖️" },
  { key: "philosophy", label: "Felsefe", emoji: "💭" },
];

const SPORTS = ["Futbol", "Basketbol", "Voleybol", "Yüzme", "Atletizm", "Tenis",
  "Badminton", "Güreş", "Judo", "Boks", "Satranç", "Golf", "Yelken", "Kürek",
  "Jimnastik", "Okçuluk", "Bisiklet", "Diğer"];

const ARTS = ["Piyano", "Keman", "Gitar", "Şan (Vokal)", "Koro", "Bale", "Modern Dans",
  "Halk Dansları", "Resim / İllüstrasyon", "Heykel", "Fotoğrafçılık",
  "Film / Video Yapımı", "Tiyatro / Drama", "Dijital Tasarım / UI-UX", "Animasyon", "Diğer"];

const SCIENCE_FIELDS = ["Yapay Zeka / Makine Öğrenmesi", "Robotik", "Nanoteknoloji",
  "Biyoteknoloji", "Yeşil Enerji / Çevre Teknolojisi", "Uzay ve Havacılık",
  "Kimya", "Matematik", "Fizik", "Tıp Bilimleri", "Diğer"];

const ESPORTS_GAMES = ["Valorant", "League of Legends", "CS2 (Counter-Strike 2)",
  "Overwatch 2", "Rocket League", "PUBG", "Fortnite", "Dota 2", "Apex Legends",
  "Super Smash Bros. Ultimate", "Marvel Rivals", "Diğer"];

const RANKS: Record<string, string[]> = {
  "Valorant": ["Iron","Bronze","Silver","Gold","Platinum","Diamond","Ascendant","Immortal","Radiant"],
  "League of Legends": ["Iron","Bronze","Silver","Gold","Platinum","Emerald","Diamond","Master","Grandmaster","Challenger"],
  "Overwatch 2": ["Bronze","Silver","Gold","Platinum","Diamond","Master","Grandmaster","Top 500"],
  "Rocket League": ["Bronze","Silver","Gold","Platinum","Diamond","Champion","Grand Champion","Supersonic Legend"],
};
const GENERIC_RANKS = ["Rekabetçi Başlangıç", "Orta Düzey", "İleri Düzey", "Yarı Profesyonel", "Profesyonel"];

const SPORT_LEVELS = [
  { value: "NATIONAL_TEAM", label: "Milli Takım / Milli Sporcu 🥇" },
  { value: "LICENSED_CLUB", label: "Lisanslı Kulüp Sporcusu" },
  { value: "HIGH_SCHOOL_VARSITY", label: "Okul Takımı / Bölgesel" },
  { value: "HOBBYIST", label: "Hobi Seviyesi" },
];
const ART_LEVELS = [
  { value: "NATIONAL_TEAM", label: "Ulusal / Uluslararası Ödüllü 🏆" },
  { value: "VARSITY_RECRUIT", label: "Konservatuar / Sanat Okulu" },
  { value: "LICENSED_CLUB", label: "Lisanslı / Sertifikalı" },
  { value: "HIGH_SCHOOL_VARSITY", label: "Okul / Yerel Sahne" },
  { value: "HOBBYIST", label: "Hobi" },
];
const SCIENCE_LEVELS = [
  { value: "NATIONAL_TEAM", label: "Uluslararası Ödül (ISEF, IMO…) 🌍" },
  { value: "VARSITY_RECRUIT", label: "Ulusal Ödül (TÜBİTAK, TR Birincisi)" },
  { value: "LICENSED_CLUB", label: "Bölgesel / İl Birincisi" },
  { value: "HIGH_SCHOOL_VARSITY", label: "Okul Projesi / Okul Birincisi" },
  { value: "HOBBYIST", label: "Bireysel Araştırma" },
];

// ─── Types ────────────────────────────────────────────────────────────────────

interface LangEntry { language_code: string; cefr_level: string; test_name: string; test_score: string; }
interface SportEntry { branch: string; level: string; portfolio_url: string; description: string; }
interface ArtEntry { branch: string; level: string; portfolio_url: string; description: string; }
interface ScienceEntry { branch: string; award_name: string; level: string; lab_interest: string; portfolio_url: string; }
interface EsportsEntry { game: string; rank: string; role: string; portfolio_url: string; }

// ─── UI helpers ───────────────────────────────────────────────────────────────

function Label({ children }: { children: React.ReactNode }) {
  return <label className="label">{children}</label>;
}

function Input(props: React.InputHTMLAttributes<HTMLInputElement>) {
  const { className, ...rest } = props;
  return (
    <input
      {...rest}
      className={`input ${className ?? ""}`}
    />
  );
}

function Select(props: React.SelectHTMLAttributes<HTMLSelectElement>) {
  const { className, ...rest } = props;
  return (
    <select
      {...rest}
      className={`select ${className ?? ""}`}
    />
  );
}

function StepHeader({ step, title, subtitle }: { step: number; title: string; subtitle: string }) {
  return (
    <div className="mb-6">
      <div className="inline-flex items-center gap-2 bg-brand-50 text-brand-700 text-xs font-bold px-3 py-1 rounded-full mb-3">
        ADIM {step} / 5
      </div>
      <h2 className="text-xl font-bold text-slate-900 leading-tight">{title}</h2>
      <p className="text-sm text-slate-500 mt-1">{subtitle}</p>
    </div>
  );
}

function ToggleChip({
  selected, onClick, children,
}: { selected: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`px-3 py-1.5 rounded-xl text-sm font-medium border transition-colors ${
        selected
          ? "bg-brand-600 border-brand-600 text-white"
          : "bg-white border-slate-200 text-slate-600 hover:border-brand-400"
      }`}
    >
      {children}
    </button>
  );
}

// ─── Progress bar ─────────────────────────────────────────────────────────────

function ProgressBar({ current, total }: { current: number; total: number }) {
  return (
    <div className="flex gap-1.5 mb-8">
      {Array.from({ length: total }).map((_, i) => (
        <div
          key={i}
          className={`h-1.5 flex-1 rounded-full transition-colors ${
            i < current ? "bg-brand-600" : i === current ? "bg-brand-300" : "bg-slate-200"
          }`}
        />
      ))}
    </div>
  );
}

// ─── Main component ───────────────────────────────────────────────────────────

export default function ProfilePage() {
  const studentId = typeof window !== "undefined" ? localStorage.getItem("kdde_student_id") ?? "" : "";
  const [step, setStep] = useState(0);

  // ── Step 1: Academic Profile ──────────────────────────────────────────────
  const [city, setCity] = useState("");
  const [birthYear, setBirthYear] = useState("");
  const [citizenship, setCitizenship] = useState("TR");
  const [dualCitizenship, setDualCitizenship] = useState("");
  const [hasBlueCard, setHasBlueCard] = useState(false);
  const [selectedSchool, setSelectedSchool] = useState("");
  const [curriculum, setCurriculum] = useState("STANDARD_YKS");
  const [gpa, setGpa] = useState("");
  const [diplomaScore, setDiplomaScore] = useState("");
  const [yksNum, setYksNum] = useState("");
  const [yksEW, setYksEW] = useState("");
  const [languages, setLanguages] = useState<LangEntry[]>([
    { language_code: "TR", cefr_level: "C2", test_name: "", test_score: "" },
  ]);

  // ── Step 2: Subject Grades & Academic Confidence ──────────────────────────
  const [highSchoolTrack, setHighSchoolTrack] = useState<"sayisal" | "ea" | "sozel" | "dil" | "">("");
  const [subjectGrades, setSubjectGrades] = useState<Record<string, string>>({});

  // ── Step 3: Motivation Profile ────────────────────────────────────────────
  const [selectedValues, setSelectedValues] = useState<string[]>([]);
  const [secondaryInterests, setSecondaryInterests] = useState<string[]>([]);
  const [careerGoalText, setCareerGoalText] = useState("");
  const [whyAbroad, setWhyAbroad] = useState("");

  // ── Step 4: Lifestyle & Future Vision ────────────────────────────────────
  const [prefersUrban, setPrefersUrban] = useState<boolean | null>(null);
  const [prefersWarm, setPrefersWarm] = useState<boolean | null>(null);
  const [stayAbroad, setStayAbroad] = useState<boolean | null>(null);
  const [wantsEntrepreneurship, setWantsEntrepreneurship] = useState<boolean | null>(null);
  const [preferredCountries, setPreferredCountries] = useState<string>("");
  const [excludedCountries, setExcludedCountries] = useState<string>("");

  // ── Step 5: Constraints + Co-curricular ──────────────────────────────────
  const [budget, setBudget] = useState("");
  const [priorApps, setPriorApps] = useState<Array<{ university_name: string; program_name: string; status: "REJECTED" | "ACCEPTED" | "PENDING" }>>([]);
  const [scholarshipLevel, setScholarshipLevel] = useState<"ESSENTIAL" | "PREFERRED" | "NOT_NECESSARY">("NOT_NECESSARY");
  const [sports, setSports] = useState<SportEntry[]>([]);
  const [arts, setArts] = useState<ArtEntry[]>([]);
  const [sciences, setSciences] = useState<ScienceEntry[]>([]);
  const [esports, setEsports] = useState<EsportsEntry[]>([]);

  // ── Status ────────────────────────────────────────────────────────────────
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  // `saved` clears itself after four seconds, which is right for a toast and
  // wrong for a call to action. `savedOnce` never resets, so the link to the
  // results stays on screen once the profile has been saved at least once.
  const [savedOnce, setSavedOnce] = useState(false);
  const [error, setError] = useState("");
  const [profileLoading, setProfileLoading] = useState(!!studentId);
  const { getElapsed } = usePageTime();

  // ── Load existing profile from DB on mount ────────────────────────────────
  useEffect(() => {
    if (!studentId) return;
    profileApi.getMatchVector(studentId).then((v: StudentVectorInput) => {
      // Step 1
      if (v.city_of_residence) setCity(v.city_of_residence);
      if (v.birth_year && v.birth_year !== 2006) setBirthYear(String(v.birth_year));
      if (v.primary_citizenship) setCitizenship(v.primary_citizenship);
      if (v.dual_citizenship) setDualCitizenship(v.dual_citizenship);
      setHasBlueCard(v.has_blue_card || false);
      if (v.high_school_name) setSelectedSchool(v.high_school_name);
      if (v.curriculum_type) setCurriculum(v.curriculum_type);
      if (v.gpa_unweighted && v.gpa_unweighted > 0) setGpa(String(v.gpa_unweighted));
      if (v.diploma_score) setDiplomaScore(String(v.diploma_score));
      if (v.yks_numerical_score) setYksNum(String(v.yks_numerical_score));
      if (v.yks_equal_weight) setYksEW(String(v.yks_equal_weight));
      if (v.languages && v.languages.length > 0) {
        setLanguages(v.languages.map((l) => ({
          language_code: l.language_code,
          cefr_level: l.cefr_level,
          test_name: l.test_name || "",
          test_score: l.test_score != null ? String(l.test_score) : "",
        })));
      }
      // Step 2
      // The track was never saved before 19 December 2026, so the form came
      // back blank with every grade box open. Older profiles have no stored
      // track: infer it from which grades were saved, the same reading the
      // engine makes, so those students do not have to answer again.
      const storedTrack = (v.high_school_track ?? "") as typeof highSchoolTrack;
      if (storedTrack && storedTrack in SUBJECTS_BY_TRACK) {
        setHighSchoolTrack(storedTrack);
      } else if (v.subject_grades && Object.keys(v.subject_grades).length > 0) {
        const keys = new Set(Object.keys(v.subject_grades).map((k) => EN_KEY_SUBJECT[k] ?? k));
        const inferred = (["sayisal", "ea", "sozel", "dil"] as const).find((t) =>
          [...keys].every((k) => SUBJECTS_BY_TRACK[t].includes(k)));
        if (inferred) setHighSchoolTrack(inferred);
      }
      if (v.subject_grades && Object.keys(v.subject_grades).length > 0) {
        const reversed: Record<string, string> = {};
        Object.entries(v.subject_grades as Record<string, number>).forEach(([enKey, val]) => {
          const trKey = EN_KEY_SUBJECT[enKey] ?? enKey;
          reversed[trKey] = String(val);
        });
        setSubjectGrades(reversed);
      }
      // Step 3
      const mot = v.motivations as { career_goals?: string[]; values?: string[]; why_abroad?: string } | null;
      if (mot) {
        if (mot.career_goals?.length) setCareerGoalText(mot.career_goals.join(", "));
        if (mot.values?.length) setSelectedValues(mot.values);
        if (mot.why_abroad) setWhyAbroad(mot.why_abroad);
      }
      if ((v.secondary_interests as string[] | null | undefined)?.length)
        setSecondaryInterests(v.secondary_interests as string[]);
      // Step 4
      const ls = v.lifestyle as { urban?: boolean | null; warm_climate?: boolean | null; preferred_countries?: string[]; excluded_countries?: string[] } | null;
      if (ls) {
        if (ls.urban != null) setPrefersUrban(ls.urban);
        if (ls.warm_climate != null) setPrefersWarm(ls.warm_climate);
        if (ls.preferred_countries?.length) setPreferredCountries(ls.preferred_countries.join(", "));
        if (ls.excluded_countries?.length) setExcludedCountries(ls.excluded_countries.join(", "));
      }
      const fv = v.future_vision as { stay_in_host_country?: boolean | null; entrepreneurship?: boolean | null } | null;
      if (fv) {
        if (fv.stay_in_host_country != null) setStayAbroad(fv.stay_in_host_country);
        if (fv.entrepreneurship != null) setWantsEntrepreneurship(fv.entrepreneurship);
      }
      // Step 5
      if (v.max_annual_budget_usd && v.max_annual_budget_usd > 0) setBudget(String(v.max_annual_budget_usd));
      if (v.scholarship_need_level) setScholarshipLevel(v.scholarship_need_level as "ESSENTIAL" | "PREFERRED" | "NOT_NECESSARY");
      if ((v.prior_applications as unknown[] | null | undefined)?.length)
        setPriorApps(v.prior_applications as Array<{ university_name: string; program_name: string; status: "REJECTED" | "ACCEPTED" | "PENDING" }>);
      // Talents
      type Talent = { category: string; title: string; branch: string; level: string; description?: string; portfolio_url?: string; in_game_rank?: string; primary_role?: string };
      if (v.talents?.length) {
        const tl = v.talents as Talent[];
        setSports(tl.filter((t) => t.category === "SPORT").map((t) => ({ branch: t.branch, level: t.level, portfolio_url: t.portfolio_url ?? "", description: t.description ?? "" })));
        setArts(tl.filter((t) => t.category === "ART").map((t) => ({ branch: t.branch, level: t.level, portfolio_url: t.portfolio_url ?? "", description: t.description ?? "" })));
        setSciences(tl.filter((t) => t.category === "SCIENCE_RESEARCH").map((t) => ({ branch: t.branch, level: t.level, award_name: t.title !== t.branch ? t.title : "", lab_interest: t.description?.replace("Lab ilgisi: ", "") ?? "", portfolio_url: t.portfolio_url ?? "" })));
        setEsports(tl.filter((t) => t.category === "ESPORTS").map((t) => ({ game: t.branch, rank: t.in_game_rank ?? "", role: t.primary_role ?? "", portfolio_url: t.portfolio_url ?? "" })));
      }
    }).catch(() => { /* profile may not exist yet — that's fine */ })
      .finally(() => setProfileLoading(false));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId]);

  // ── Helpers ───────────────────────────────────────────────────────────────

  function handleSchoolChange(name: string) {
    setSelectedSchool(name);
    const s = HIGH_SCHOOLS.find((h) => h.name === name);
    if (s) setCurriculum(s.curriculum);
  }

  function addLang() { setLanguages([...languages, { language_code: "EN", cefr_level: "B1", test_name: "", test_score: "" }]); }
  function addSchoolLang(code: string) {
    // Level left empty on purpose: the student picks it. A row saved without
    // a level is dropped rather than guessed.
    setLanguages([...languages, { language_code: code, cefr_level: "", test_name: "", test_score: "" }]);
  }
  function removeLang(i: number) { setLanguages(languages.filter((_, idx) => idx !== i)); }
  function updateLang(i: number, f: keyof LangEntry, v: string) {
    setLanguages(languages.map((l, idx) => idx === i ? { ...l, [f]: v } : l));
  }

  function toggleValue(key: string) {
    setSelectedValues((prev) =>
      prev.includes(key) ? prev.filter((v) => v !== key) : prev.length < 3 ? [...prev, key] : prev
    );
  }

  function toggleInterest(key: string) {
    setSecondaryInterests((prev) =>
      prev.includes(key) ? prev.filter((v) => v !== key) : prev.length < 3 ? [...prev, key] : prev
    );
  }

  function addSport() { setSports([...sports, { branch: "Yüzme", level: "HIGH_SCHOOL_VARSITY", portfolio_url: "", description: "" }]); }
  function removeSport(i: number) { setSports(sports.filter((_, idx) => idx !== i)); }
  function updateSport(i: number, f: keyof SportEntry, v: string) { setSports(sports.map((s, idx) => idx === i ? { ...s, [f]: v } : s)); }

  function addArt() { setArts([...arts, { branch: "Piyano", level: "HIGH_SCHOOL_VARSITY", portfolio_url: "", description: "" }]); }
  function removeArt(i: number) { setArts(arts.filter((_, idx) => idx !== i)); }
  function updateArt(i: number, f: keyof ArtEntry, v: string) { setArts(arts.map((a, idx) => idx === i ? { ...a, [f]: v } : a)); }

  function addScience() { setSciences([...sciences, { branch: "Yapay Zeka / Makine Öğrenmesi", award_name: "", level: "HIGH_SCHOOL_VARSITY", lab_interest: "", portfolio_url: "" }]); }
  function removeScience(i: number) { setSciences(sciences.filter((_, idx) => idx !== i)); }
  function updateScience(i: number, f: keyof ScienceEntry, v: string) { setSciences(sciences.map((s, idx) => idx === i ? { ...s, [f]: v } : s)); }

  function addEsports() { setEsports([...esports, { game: "Valorant", rank: "", role: "", portfolio_url: "" }]); }
  function removeEsports(i: number) { setEsports(esports.filter((_, idx) => idx !== i)); }
  function updateEsports(i: number, f: keyof EsportsEntry, v: string) { setEsports(esports.map((e, idx) => idx === i ? { ...e, [f]: v } : e)); }

  // ── Save ───────────────────────────────────────────────────────────────────

  async function handleSave() {
    setSaving(true); setError("");

    const allTalents = [
      ...sports.map((s) => ({ category: "SPORT" as const, title: s.branch, branch: s.branch, level: s.level as never, description: s.description || undefined, portfolio_url: s.portfolio_url || undefined, in_game_rank: undefined, primary_role: undefined })),
      ...arts.map((a) => ({ category: "ART" as const, title: a.branch, branch: a.branch, level: a.level as never, description: a.description || undefined, portfolio_url: a.portfolio_url || undefined, in_game_rank: undefined, primary_role: undefined })),
      ...sciences.map((sc) => ({ category: "SCIENCE_RESEARCH" as const, title: sc.award_name || sc.branch, branch: sc.branch, level: sc.level as never, description: sc.lab_interest ? `Lab ilgisi: ${sc.lab_interest}` : undefined, portfolio_url: sc.portfolio_url || undefined, in_game_rank: undefined, primary_role: undefined })),
      ...esports.map((ep) => ({ category: "ESPORTS" as const, title: `${ep.game} - ${ep.rank}`, branch: ep.game, level: "HIGH_SCHOOL_VARSITY" as const, description: undefined, portfolio_url: ep.portfolio_url || undefined, in_game_rank: ep.rank || undefined, primary_role: ep.role || undefined })),
    ];

    // Map Turkish display labels → English canonical keys (matching.py expects English)
    // Only the boxes the chosen track shows. Switching from Sayısal to Sözel
    // hid the Mathematics and Physics boxes but kept their values in state,
    // and they were still sent — so a student who "removed" every numerical
    // grade went on being ranked as a numerical student.
    const visibleSubjects = new Set(SUBJECTS_BY_TRACK[highSchoolTrack] ?? SUBJECTS_BY_TRACK[""]);
    const subjectGradesClean: Record<string, number> = {};
    Object.entries(subjectGrades).forEach(([k, v]) => {
      if (!visibleSubjects.has(k)) return;
      const n = parseFloat(v);
      if (!isNaN(n)) subjectGradesClean[SUBJECT_EN_KEY[k] ?? k] = n;
    });

    const lifestyle = {
      urban: prefersUrban,
      warm_climate: prefersWarm,
      preferred_countries: preferredCountries
        ? preferredCountries.split(",").map((c) => c.trim()).filter(Boolean)
        : [],
      excluded_countries: excludedCountries
        ? excludedCountries.split(",").map((c) => c.trim()).filter(Boolean)
        : [],
    };

    const futureVision = {
      stay_in_host_country: stayAbroad,
      return_to_turkey: stayAbroad === false ? true : null,
      entrepreneurship: wantsEntrepreneurship,
    };

    const motivations = {
      career_goals: careerGoalText
        ? careerGoalText.split(",").map((g) => g.trim()).filter(Boolean)
        : [],
      values: selectedValues,
      why_abroad: whyAbroad || undefined,
    };

    const secondary_interests = secondaryInterests.length > 0 ? secondaryInterests : undefined;

    const ELITE_SCHOOLS = new Set(["Robert College of Istanbul", "Koç School", "Hisar School"]);
    try {
      await profileApi.update(studentId, {
        student_id: studentId,
        city_of_residence: city,
        birth_year: parseInt(birthYear) || 2006,
        primary_citizenship: citizenship,
        dual_citizenship: dualCitizenship || undefined,
        has_blue_card: hasBlueCard,
        high_school_name: selectedSchool || undefined,
        high_school_tier: ELITE_SCHOOLS.has(selectedSchool) ? "ELITE" : "STANDARD",
        curriculum_type: curriculum as never,
        gpa_unweighted: parseFloat(gpa) || 0,
        diploma_score: diplomaScore ? parseFloat(diplomaScore) : undefined,
        yks_numerical_score: yksNum ? parseFloat(yksNum) : undefined,
        yks_equal_weight: yksEW ? parseFloat(yksEW) : undefined,
        max_annual_budget_usd: parseFloat(budget) || 0,
        scholarship_need_level: scholarshipLevel,
        prior_applications: priorApps.filter((a) => a.university_name.trim()),
        secondary_interests,
        subject_grades: Object.keys(subjectGradesClean).length ? subjectGradesClean : undefined,
        high_school_track: highSchoolTrack || undefined,
        motivations,
        lifestyle,
        future_vision: futureVision,
        languages: languages.filter((l) => l.cefr_level).map((l) => ({
          language_code: l.language_code,
          cefr_level: l.cefr_level,
          test_name: l.test_name || undefined,
          test_score: l.test_score ? parseFloat(l.test_score) : undefined,
        })),
        talents: allTalents,
        // Assessment defaults (filled by assessment pages — profile save does NOT overwrite them)
        realistic: 50, investigative: 50, artistic: 50, social: 50, enterprising: 50, conventional: 50,
        openness: 50, conscientiousness: 50, extraversion: 50, agreeableness: 50,
        emotional_stability: 50, flexibility: 50,
        cultural_empathy: 50, social_initiative: 50, open_mindedness: 50, emotional_stability_mpq: 50, transition_safety: 50,
      });
      // The results page caches its ranking for thirty minutes. It was built
      // from the profile as it was before this save, so it is now wrong:
      // drop it and let the next visit re-run matching. Without this, a
      // student who changed school or languages kept seeing the old list
      // under a header showing the new profile.
      invalidateMatchCache();
      setSaved(true);
      setSavedOnce(true);
      track("profile_completed", { time_spent_s: getElapsed() });
      setTimeout(() => setSaved(false), 4000);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Kaydetme hatası.");
    } finally {
      setSaving(false);
    }
  }

  // ── Navigation ─────────────────────────────────────────────────────────────

  function next() { setStep((s) => Math.min(4, s + 1)); window.scrollTo(0, 0); }
  function prev() { setStep((s) => Math.max(0, s - 1)); window.scrollTo(0, 0); }

  // ─── Render ───────────────────────────────────────────────────────────────

  const schoolLang = SCHOOL_LANGUAGE[curriculum];
  const showYKS = ["STANDARD_YKS", "VOCATIONAL_YKS", "ANADOLU_LISESI", "MESLEK_LISESI", "FRENCH_BAC_BILATERAL"].includes(curriculum);
  const showDiploma = ["ABITUR", "ABITUR_GERMAN", "MATURA", "IB", "IB_DIPLOMA"].includes(curriculum);

  if (profileLoading) {
    return (
      <div className="max-w-xl mx-auto px-4 py-6 flex flex-col items-center justify-center h-64 gap-3">
        <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-sm text-slate-400">Profil yükleniyor…</p>
      </div>
    );
  }

  return (
    <div className="max-w-xl mx-auto px-4 py-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Profilim</h1>
        <p className="text-sm text-slate-500 mt-1">
          Eşleştirme kalitesi ve burs hesaplamaları buraya bağlı — eksiksiz doldur.
        </p>
      </div>

      <ProgressBar current={step} total={5} />

      {/* ════════════════════════════════════════════════════════
          STEP 1 — Akademik Profil
      ════════════════════════════════════════════════════════ */}
      {step === 0 && (
        <div className="space-y-6">
          <StepHeader
            step={1}
            title="Akademik Profil"
            subtitle="Lise, notlar ve dil bilgisi — 3 dakika"
          />

          {/* Demographics */}
          <div className="space-y-4 p-5 bg-white border border-slate-100 rounded-2xl shadow-sm">
            <h3 className="font-semibold text-slate-700 text-sm">Kişisel Bilgiler</h3>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>Yaşadığın Şehir</Label>
                <Input value={city} onChange={(e) => setCity(e.target.value)} placeholder="İstanbul" />
              </div>
              <div>
                <Label>Doğum Yılı</Label>
                <Input type="number" min="1940" max="2015" value={birthYear} onChange={(e) => setBirthYear(e.target.value)} placeholder="2007" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>Birincil Vatandaşlık</Label>
                <Select value={citizenship} onChange={(e) => setCitizenship(e.target.value)}>
                  {COUNTRIES.map((c) => (
                    <option key={c.code} value={c.code}>{c.label} ({c.code})</option>
                  ))}
                </Select>
              </div>
              <div>
                <Label>İkinci Vatandaşlık (varsa)</Label>
                <Select value={dualCitizenship} onChange={(e) => setDualCitizenship(e.target.value)}>
                  <option value="">— Yok —</option>
                  {COUNTRIES.map((c) => (
                    <option key={c.code} value={c.code}>{c.label} ({c.code})</option>
                  ))}
                </Select>
              </div>
            </div>
            <label className="flex items-center gap-2.5 cursor-pointer group">
              <input
                type="checkbox"
                checked={hasBlueCard}
                onChange={(e) => setHasBlueCard(e.target.checked)}
                className="w-4 h-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500 cursor-pointer"
              />
              <span className="text-sm text-slate-600 group-hover:text-slate-800 transition-colors">
                Mavi Kart (TR Mavi Kart sahibiyim)
              </span>
            </label>
          </div>

          {/* High School */}
          <div className="space-y-4 p-5 bg-white border border-slate-100 rounded-2xl shadow-sm">
            <h3 className="font-semibold text-slate-700 text-sm">Lise & Müfredat</h3>
            <div>
              <Label>Liseni Seç</Label>
              <Select value={selectedSchool} onChange={(e) => handleSchoolChange(e.target.value)}>
                <option value="">— Lise seç —</option>
                {HIGH_SCHOOLS.map((h) => (
                  <option key={h.name} value={h.name}>{h.name}</option>
                ))}
              </Select>
            </div>
            <div>
              <Label>Müfredat Tipi</Label>
              <Select value={curriculum} onChange={(e) => setCurriculum(e.target.value)}>
                {Object.entries(CURRICULUM_LABELS).map(([v, l]) => (
                  <option key={v} value={v}>{l}</option>
                ))}
              </Select>
              {/* Choosing a school fills in its signature programme, but at most of these
                  schools only part of each class takes the IB Diploma or five AP exams.
                  The rest hold a standard Turkish diploma and must not get IB/AP entry rules. */}
              {["IB", "AP5_TRACK"].includes(curriculum) && (
                <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                  Okulun bu programı sunuyor olabilir ama herkes almıyor. Sen{" "}
                  {curriculum === "IB" ? "IB Diploma Programı'nı (DP)" : "AP sınavlarını"} almıyorsan
                  müfredatı &quot;Standart YKS&quot; olarak değiştir.
                </p>
              )}
            </div>
          </div>

          {/* Academic Scores */}
          <div className="space-y-4 p-5 bg-white border border-slate-100 rounded-2xl shadow-sm">
            <h3 className="font-semibold text-slate-700 text-sm">Notlar & Puanlar</h3>
            {/* Younger students were reading the exam fields as a prerequisite and
                stopping. They are optional, and an incomplete score never lowers a
                recommendation — it only widens the estimate, which the confidence
                indicator already communicates. Saying so here prevents the drop-off. */}
            <p className="text-xs text-slate-500 -mt-1 leading-relaxed">
              Henüz sınava girmediysen ilgili alanları boş bırak — sonuç alman için
              gerekli değil. Eksik bilgi puanını düşürmez, yalnızca tahmini aralığı
              genişletir. Erken aşamadaysan bu bir dezavantaj değil: eksikleri
              kapatmak için hâlâ zamanın var ve sistem sana ne yapman gerektiğini
              söyler.
            </p>
            <div>
              <Label>GPA (4.0 üzerinden)</Label>
              <Input type="number" step="0.01" min="0" max="4" value={gpa} onChange={(e) => setGpa(e.target.value)} placeholder="3.75" />
            </div>
            {showDiploma && (
              <div>
                <Label>Diplom Notu / Matura Puanı (varsa)</Label>
                <Input type="number" step="0.01" value={diplomaScore} onChange={(e) => setDiplomaScore(e.target.value)} placeholder="Abitur: 1.0–4.0 | IB: 1–45" />
              </div>
            )}
            {showYKS && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label>YKS Sayısal Puanı (varsa)</Label>
                  <Input type="number" value={yksNum} onChange={(e) => setYksNum(e.target.value)} placeholder="Girmediysen boş bırak" />
                </div>
                <div>
                  <Label>YKS Eşit Ağırlık (varsa)</Label>
                  <Input type="number" value={yksEW} onChange={(e) => setYksEW(e.target.value)} placeholder="Girmediysen boş bırak" />
                </div>
              </div>
            )}
          </div>

          {/* Languages */}
          <div className="space-y-3 p-5 bg-white border border-slate-100 rounded-2xl shadow-sm">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-slate-700 text-sm">Yabancı Diller</h3>
              <button type="button" onClick={addLang}
                className="text-xs font-semibold text-brand-600 bg-brand-50 px-3 py-1 rounded-full hover:bg-brand-100">
                + Dil Ekle
              </button>
            </div>
            {languages.map((lang, i) => (
              <div key={i} className="grid grid-cols-12 gap-2 items-start">
                <div className="col-span-4">
                  <Select value={lang.language_code} onChange={(e) => updateLang(i, "language_code", e.target.value)}>
                    {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
                  </Select>
                </div>
                <div className="col-span-3">
                  <Select value={lang.cefr_level} onChange={(e) => updateLang(i, "cefr_level", e.target.value)}>
                    {!lang.cefr_level && <option value="">Seviye seç</option>}
                    {CEFR.map((c) => <option key={c} value={c}>{c}</option>)}
                  </Select>
                </div>
                <div className="col-span-3">
                  <Input value={lang.test_name} onChange={(e) => updateLang(i, "test_name", e.target.value)} placeholder="IELTS…" />
                </div>
                <div className="col-span-2">
                  {languages.length > 1 ? (
                    <button type="button" onClick={() => removeLang(i)}
                      className="w-full py-2.5 text-slate-400 hover:text-red-500 rounded-xl border border-slate-200 text-sm">
                      ✕
                    </button>
                  ) : <div className="h-10" />}
                </div>
              </div>
            ))}
            {schoolLang && !languages.some((l) => l.language_code === schoolLang.code) && (
              <div className="flex items-start justify-between gap-3 p-3 bg-amber-50 border border-amber-200 rounded-xl">
                <p className="text-xs text-amber-800 leading-relaxed">
                  Okulunda eğitim {schoolLang.lower} veriliyor. {schoolLang.label} seviyeni
                  eklersen bu dildeki programlar daha doğru değerlendirilir.
                </p>
                <button type="button" onClick={() => addSchoolLang(schoolLang.code)}
                  className="shrink-0 text-xs font-semibold text-amber-800 bg-white border border-amber-300 px-3 py-1 rounded-full hover:bg-amber-100">
                  + {schoolLang.label} ekle
                </button>
              </div>
            )}
            {languages.some((l) => !l.cefr_level) && (
              <p className="text-xs text-slate-500">Seviyesi seçilmeyen dil kaydedilmez.</p>
            )}
          </div>

          <div className="flex justify-end">
            <button type="button" onClick={next} className="btn-primary">
              Devam →
            </button>
          </div>
        </div>
      )}

      {/* ════════════════════════════════════════════════════════
          STEP 2 — Ders Notları & Akademik Güven
      ════════════════════════════════════════════════════════ */}
      {step === 1 && (
        <div className="space-y-6">
          <StepHeader
            step={2}
            title="Ders Notları & Akademik Güven"
            subtitle="Hangi derslerde güçlüsün? Bu, bölüm eşleşmesini şekillendirir."
          />

          {/* High school track selector */}
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
            <h3 className="font-semibold text-slate-700 text-sm">Lise Alanın (YKS)</h3>
            <p className="text-xs text-slate-400">Seçtiğin alan, hangi ders notlarının sorulacağını belirler.</p>
            <div className="grid grid-cols-2 gap-2">
              {([
                { v: "sayisal", label: "Sayısal",        desc: "Mat · Fiz · Kim · Biy" },
                { v: "ea",      label: "Eşit Ağırlık",   desc: "Mat · Türkçe · Tarih" },
                { v: "sozel",   label: "Sözel",           desc: "Türkçe · Tarih · Fels." },
                { v: "dil",     label: "Dil",             desc: "Yoğun dil eğitimi" },
              ] as const).map(({ v, label, desc }) => (
                <button
                  key={v}
                  type="button"
                  onClick={() => setHighSchoolTrack(highSchoolTrack === v ? "" : v)}
                  className={`p-3 rounded-xl border text-left transition-colors ${
                    highSchoolTrack === v
                      ? "bg-brand-50 border-brand-500 text-brand-800"
                      : "bg-white border-slate-200 text-slate-700 hover:border-slate-300"
                  }`}
                >
                  <p className="text-sm font-semibold">{label}</p>
                  <p className="text-xs text-slate-400 mt-0.5">{desc}</p>
                </button>
              ))}
            </div>
          </div>

          {/* Subject grades — filtered by selected track */}
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
            <h3 className="font-semibold text-slate-700 text-sm">Ders Notları (100 üzerinden)</h3>
            <p className="text-xs text-slate-400">Bildiğin dersleri doldur, diğerlerini boş bırak.</p>
            <div className="grid grid-cols-2 gap-3">
              {(SUBJECTS_BY_TRACK[highSchoolTrack] ?? SUBJECTS_BY_TRACK[""]).map((s) => (
                <div key={s}>
                  <Label>{s}</Label>
                  <Input
                    type="number" min="0" max="100"
                    value={subjectGrades[s] ?? ""}
                    onChange={(e) => setSubjectGrades({ ...subjectGrades, [s]: e.target.value })}
                    placeholder="0–100"
                  />
                </div>
              ))}
            </div>
          </div>

          {/* "Akademik Yoğunluk Toleransı" was removed on 16 December 2026.
              It was compared against a programme field called `high_workload`,
              which build_catalogue.py sets as `inst == "UNIVERSITAET"` — it is
              institution type under another name, and it is absent entirely on
              the 600 UK records. A student who said they could not cope with
              intensity lost up to 25 points on that basis. The question is a
              fair one; there is nothing on the programme side to compare it
              against. See docs/psychometric-findings-log.md Part 18. */}

          <div className="flex gap-3 justify-between">
            <button type="button" onClick={prev} className="btn-secondary">
              ← Geri
            </button>
            <button type="button" onClick={next} className="btn-primary">
              Devam →
            </button>
          </div>
        </div>
      )}

      {/* ════════════════════════════════════════════════════════
          STEP 3 — Motivasyon Profili
      ════════════════════════════════════════════════════════ */}
      {step === 2 && (
        <div className="space-y-6">
          <StepHeader
            step={3}
            title="Motivasyon Profili"
            subtitle="Seni ne harekete geçiriyor? En fazla 3 değer seç."
          />

          {/* The motivation term was removed from scoring on 16 December 2026:
              it matched against `career_tags`, a field present on 94 of 994
              records, so these answers could only ever lift the ninety-four
              programmes we wrote by hand (F21). The questions stay because the
              answers are shown back in the student's report, and the notice
              below says so plainly. Asking for something and letting the
              student believe it moves their ranking would be the dishonest
              version of keeping it. */}
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
            <p className="text-xs text-slate-500 leading-relaxed">
              <span className="font-semibold text-slate-600">Bu bölüm raporun için.</span>{" "}
              Cevapların program sıralamanı etkilemiyor — raporunda kendi
              profilini okuyabilmen için saklanıyor. Sıralama akademik
              uygunluk, maliyet, dil ve ilgi profiline göre hesaplanıyor.
            </p>
          </div>

          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-slate-700 text-sm">Kariyer Değerlerin</h3>
              <span className="text-xs text-slate-400">{selectedValues.length}/3 seçildi</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {CAREER_VALUES.map(({ key, label, emoji }) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => toggleValue(key)}
                  disabled={!selectedValues.includes(key) && selectedValues.length >= 3}
                  className={`flex items-center gap-2 p-3 rounded-xl border text-left text-sm transition-colors ${
                    selectedValues.includes(key)
                      ? "bg-brand-600 border-brand-600 text-white"
                      : "bg-white border-slate-200 text-slate-600 hover:border-brand-400 disabled:opacity-40"
                  }`}
                >
                  <span>{emoji}</span>
                  <span className="font-medium">{label}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-4">
            <h3 className="font-semibold text-slate-700 text-sm">Kariyer Hedeflerin</h3>
            <div>
              <Label>Gelecekte ne olmak istiyorsun?</Label>
              <Input
                value={careerGoalText}
                onChange={(e) => setCareerGoalText(e.target.value)}
                placeholder="Yapay zeka mühendisi, startup kurucu, diplomat…"
              />
              <p className="text-xs text-slate-400 mt-1">Birden fazla varsa virgülle ayır</p>
            </div>
            <div>
              <Label>Neden yurt dışında okumak istiyorsun?</Label>
              <textarea
                value={whyAbroad}
                onChange={(e) => setWhyAbroad(e.target.value)}
                rows={3}
                placeholder="Küresel perspektif kazanmak, dil öğrenmek, belirli bir ülkede kariyer…"
                className="textarea"
              />
            </div>
          </div>

          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-slate-700 text-sm">İlgi Alanların</h3>
                <p className="text-xs text-slate-400 mt-0.5">Bölümünün dışında seni çeken konular — en fazla 3</p>
              </div>
              <span className="text-xs text-slate-400">{secondaryInterests.length}/3 seçildi</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {SECONDARY_INTERESTS.map(({ key, label, emoji }) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => toggleInterest(key)}
                  disabled={!secondaryInterests.includes(key) && secondaryInterests.length >= 3}
                  className={`flex items-center gap-2 p-3 rounded-xl border text-left text-sm transition-colors ${
                    secondaryInterests.includes(key)
                      ? "bg-violet-600 border-violet-600 text-white"
                      : "bg-white border-slate-200 text-slate-600 hover:border-violet-400 disabled:opacity-40"
                  }`}
                >
                  <span>{emoji}</span>
                  <span className="font-medium">{label}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="flex gap-3 justify-between">
            <button type="button" onClick={prev} className="btn-secondary">
              ← Geri
            </button>
            <button type="button" onClick={next} className="btn-primary">
              Devam →
            </button>
          </div>
        </div>
      )}

      {/* ════════════════════════════════════════════════════════
          STEP 4 — Yaşam Tarzı & Gelecek Vizyonu
      ════════════════════════════════════════════════════════ */}
      {step === 3 && (
        <div className="space-y-6">
          <StepHeader
            step={4}
            title="Yaşam Tarzı & Gelecek Vizyonu"
            subtitle="Nerede ve nasıl yaşamak istiyorsun? Şehir uyumu için kritik."
          />

          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-5">
            <h3 className="font-semibold text-slate-700 text-sm">Şehir Tercihleri</h3>

            {/* Urban */}
            <div>
              <Label>Şehir büyüklüğü tercihin?</Label>
              <div className="flex gap-2 mt-1">
                {[
                  { val: true, label: "🏙️ Büyük şehir" },
                  { val: false, label: "🌿 Küçük şehir / kasaba" },
                ].map(({ val, label }) => (
                  <ToggleChip key={String(val)} selected={prefersUrban === val} onClick={() => setPrefersUrban(val)}>
                    {label}
                  </ToggleChip>
                ))}
              </div>
            </div>

            {/* Climate */}
            <div>
              <Label>İklim tercihin?</Label>
              <div className="flex gap-2 mt-1">
                {[
                  { val: true, label: "☀️ Sıcak / Akdeniz iklimi" },
                  { val: false, label: "🌧️ Serin / dört mevsim" },
                ].map(({ val, label }) => (
                  <ToggleChip key={String(val)} selected={prefersWarm === val} onClick={() => setPrefersWarm(val)}>
                    {label}
                  </ToggleChip>
                ))}
              </div>
            </div>

            {/* "Sakin bir kampüs şehri mi istersin?" was removed on 16 December
                2026. It compared against `city_small`, which exists on 156 of 994
                records, and it duplicated the city-size question directly above
                it. Asking a student something the catalogue cannot answer is a
                question that costs them time and returns nothing. */}
          </div>

          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-5">
            <h3 className="font-semibold text-slate-700 text-sm">Gelecek Vizyonu</h3>

            <div>
              <Label>Mezun olduktan sonra hedefin?</Label>
              <div className="flex flex-col gap-2 mt-1">
                {[
                  { val: true, label: "🌍 O ülkede kalmak / uluslararası kariyer" },
                  { val: false, label: "🇹🇷 Türkiye'ye dönmek" },
                ].map(({ val, label }) => (
                  <button
                    key={String(val)}
                    type="button"
                    onClick={() => setStayAbroad(val)}
                    className={`flex items-center gap-2 p-3 rounded-xl border text-sm text-left transition-colors ${
                      stayAbroad === val
                        ? "bg-brand-50 border-brand-500 text-brand-800"
                        : "bg-white border-slate-200 text-slate-700 hover:border-slate-300"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <Label>Girişimcilik / kendi işini kurma ilgin?</Label>
              <div className="flex gap-2 mt-1">
                {[
                  { val: true, label: "🚀 Evet, startup kurmak istiyorum" },
                  { val: false, label: "💼 Kurumsal kariyer" },
                ].map(({ val, label }) => (
                  <ToggleChip key={String(val)} selected={wantsEntrepreneurship === val} onClick={() => setWantsEntrepreneurship(val)}>
                    {label}
                  </ToggleChip>
                ))}
              </div>
            </div>
          </div>

          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-4">
            <h3 className="font-semibold text-slate-700 text-sm">Ülke Tercihleri</h3>
            <div>
              <Label>Tercih ettiğin ülkeler (isteğe bağlı)</Label>
              <Input
                value={preferredCountries}
                onChange={(e) => setPreferredCountries(e.target.value)}
                placeholder="Almanya, Kanada, Hollanda…"
              />
              <p className="text-xs text-slate-400 mt-1">Virgülle ayır</p>
            </div>
            <div>
              <Label>Kesinlikle gitmek istemediğin ülkeler</Label>
              <Input
                value={excludedCountries}
                onChange={(e) => setExcludedCountries(e.target.value)}
                placeholder="ABD, Japonya…"
              />
            </div>
          </div>

          <div className="flex gap-3 justify-between">
            <button type="button" onClick={prev} className="btn-secondary">
              ← Geri
            </button>
            <button type="button" onClick={next} className="btn-primary">
              Devam →
            </button>
          </div>
        </div>
      )}

      {/* ════════════════════════════════════════════════════════
          STEP 5 — Kısıtlamalar & Ko-Müfredat
      ════════════════════════════════════════════════════════ */}
      {step === 4 && (
        <div className="space-y-6">
          <StepHeader
            step={5}
            title="Bütçe, Burs & Yetenekler"
            subtitle="Son adım — yaklaşık 2 dakika."
          />

          {/* Budget */}
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-4">
            <h3 className="font-semibold text-slate-700 text-sm">Finansal Durum</h3>
            <div>
              <Label>Yıllık Maksimum Bütçe (USD)</Label>
              <Input
                type="number"
                min="1000"
                max="250000"
                step="500"
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                placeholder="Toplam: öğrenim + yaşam + seyahat"
              />
              <p className="text-xs text-slate-400 mt-1">
                Örnek: Almanya €20.000 (yaşam) + €350 (harç) ≈ $22.000
              </p>
            </div>

            <div>
              <Label>Burs İhtiyacı</Label>
              <div className="flex flex-col gap-2 mt-1">
                {[
                  { val: "ESSENTIAL", label: "🔴 Zorunlu — burssuz gitmeyi düşünemem", desc: "Bursu olmayan programlar listeden çıkar" },
                  { val: "PREFERRED", label: "🟡 Tercih edilir — burs olursa iyi olur", desc: "Burssuz programlar hafifçe aşağıda sıralanır" },
                  { val: "NOT_NECESSARY", label: "🟢 Gerekli değil — tam finansman hazır", desc: "Burs durumu sıralamayı etkilemez" },
                ].map(({ val, label, desc }) => (
                  <button
                    key={val}
                    type="button"
                    onClick={() => setScholarshipLevel(val as typeof scholarshipLevel)}
                    className={`flex flex-col gap-0.5 p-3 rounded-xl border text-left transition-colors ${
                      scholarshipLevel === val
                        ? "bg-brand-50 border-brand-500"
                        : "bg-white border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <span className={`text-sm font-semibold ${scholarshipLevel === val ? "text-brand-800" : "text-slate-700"}`}>
                      {label}
                    </span>
                    <span className="text-xs text-slate-400">{desc}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Prior Applications */}
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-slate-700 text-sm">Geçmiş Başvurular</h3>
                <p className="text-xs text-slate-400 mt-0.5">Reddedilen üniversiteler sonuçlardan otomatik çıkarılır</p>
              </div>
              <button
                type="button"
                onClick={() => setPriorApps([...priorApps, { university_name: "", program_name: "", status: "REJECTED" }])}
                className="text-xs font-semibold text-brand-600 bg-brand-50 px-3 py-1 rounded-full hover:bg-brand-100"
              >
                + Başvuru Ekle
              </button>
            </div>

            {priorApps.length === 0 && (
              <p className="text-xs text-slate-400 italic">Henüz başvuru eklenmedi.</p>
            )}

            {priorApps.map((app, i) => (
              <div key={i} className="grid grid-cols-12 gap-2 items-center">
                <div className="col-span-5">
                  <Input
                    value={app.university_name}
                    onChange={(e) => setPriorApps(priorApps.map((a, idx) => idx === i ? { ...a, university_name: e.target.value } : a))}
                    placeholder="Üniversite adı (örn. TUM)"
                  />
                </div>
                <div className="col-span-4">
                  <Input
                    value={app.program_name}
                    onChange={(e) => setPriorApps(priorApps.map((a, idx) => idx === i ? { ...a, program_name: e.target.value } : a))}
                    placeholder="Bölüm (isteğe bağlı)"
                  />
                </div>
                <div className="col-span-2">
                  <Select
                    value={app.status}
                    onChange={(e) => setPriorApps(priorApps.map((a, idx) => idx === i ? { ...a, status: e.target.value as "REJECTED" | "ACCEPTED" | "PENDING" } : a))}
                  >
                    <option value="REJECTED">❌ Red</option>
                    <option value="ACCEPTED">✅ Kabul</option>
                    <option value="PENDING">⏳ Bekliyor</option>
                  </Select>
                </div>
                <div className="col-span-1 flex justify-center">
                  <button
                    type="button"
                    onClick={() => setPriorApps(priorApps.filter((_, idx) => idx !== i))}
                    className="text-slate-400 hover:text-red-500 text-lg"
                  >
                    ✕
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Co-curricular */}
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-4">
            <h3 className="font-semibold text-slate-700 text-sm">Ko-Müfredat Profili (isteğe bağlı)</h3>
            <p className="text-xs text-slate-400">Spor, sanat, bilim veya e-spor geçmişin burs ve programlara erişimi etkiler.</p>

            {/* Sports */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-600 uppercase tracking-wide">Spor</span>
                <button type="button" onClick={addSport}
                  className="text-xs text-brand-600 font-semibold bg-brand-50 px-2 py-0.5 rounded-full hover:bg-brand-100">
                  + Ekle
                </button>
              </div>
              {sports.map((s, i) => (
                <div key={i} className="p-3 bg-slate-50 rounded-xl space-y-2">
                  <div className="flex gap-2">
                    <Select className="flex-1" value={s.branch} onChange={(e) => updateSport(i, "branch", e.target.value)}>
                      {SPORTS.map((sp) => <option key={sp} value={sp}>{sp}</option>)}
                    </Select>
                    <button type="button" onClick={() => removeSport(i)} className="text-slate-400 hover:text-red-500 px-2">✕</button>
                  </div>
                  <Select value={s.level} onChange={(e) => updateSport(i, "level", e.target.value)}>
                    {SPORT_LEVELS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                  </Select>
                  <Input value={s.portfolio_url} onChange={(e) => updateSport(i, "portfolio_url", e.target.value)} placeholder="Profil linki / video (isteğe bağlı)" />
                </div>
              ))}
            </div>

            {/* Arts */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-600 uppercase tracking-wide">Sanat & Müzik</span>
                <button type="button" onClick={addArt}
                  className="text-xs text-brand-600 font-semibold bg-brand-50 px-2 py-0.5 rounded-full hover:bg-brand-100">
                  + Ekle
                </button>
              </div>
              {arts.map((a, i) => (
                <div key={i} className="p-3 bg-slate-50 rounded-xl space-y-2">
                  <div className="flex gap-2">
                    <Select className="flex-1" value={a.branch} onChange={(e) => updateArt(i, "branch", e.target.value)}>
                      {ARTS.map((art) => <option key={art} value={art}>{art}</option>)}
                    </Select>
                    <button type="button" onClick={() => removeArt(i)} className="text-slate-400 hover:text-red-500 px-2">✕</button>
                  </div>
                  <Select value={a.level} onChange={(e) => updateArt(i, "level", e.target.value)}>
                    {ART_LEVELS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                  </Select>
                  <Input value={a.portfolio_url} onChange={(e) => updateArt(i, "portfolio_url", e.target.value)} placeholder="Portfolio / SoundCloud linki" />
                </div>
              ))}
            </div>

            {/* Science */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-600 uppercase tracking-wide">Bilim & Araştırma</span>
                <button type="button" onClick={addScience}
                  className="text-xs text-brand-600 font-semibold bg-brand-50 px-2 py-0.5 rounded-full hover:bg-brand-100">
                  + Ekle
                </button>
              </div>
              {sciences.map((sc, i) => (
                <div key={i} className="p-3 bg-slate-50 rounded-xl space-y-2">
                  <div className="flex gap-2">
                    <Select className="flex-1" value={sc.branch} onChange={(e) => updateScience(i, "branch", e.target.value)}>
                      {SCIENCE_FIELDS.map((sf) => <option key={sf} value={sf}>{sf}</option>)}
                    </Select>
                    <button type="button" onClick={() => removeScience(i)} className="text-slate-400 hover:text-red-500 px-2">✕</button>
                  </div>
                  <Input value={sc.award_name} onChange={(e) => updateScience(i, "award_name", e.target.value)} placeholder="Ödül adı / proje adı" />
                  <Select value={sc.level} onChange={(e) => updateScience(i, "level", e.target.value)}>
                    {SCIENCE_LEVELS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                  </Select>
                </div>
              ))}
            </div>

            {/* Esports */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-600 uppercase tracking-wide">E-Spor</span>
                <button type="button" onClick={addEsports}
                  className="text-xs text-brand-600 font-semibold bg-brand-50 px-2 py-0.5 rounded-full hover:bg-brand-100">
                  + Ekle
                </button>
              </div>
              {esports.map((ep, i) => (
                <div key={i} className="p-3 bg-slate-50 rounded-xl space-y-2">
                  <div className="flex gap-2">
                    <Select className="flex-1" value={ep.game} onChange={(e) => updateEsports(i, "game", e.target.value)}>
                      {ESPORTS_GAMES.map((g) => <option key={g} value={g}>{g}</option>)}
                    </Select>
                    <button type="button" onClick={() => removeEsports(i)} className="text-slate-400 hover:text-red-500 px-2">✕</button>
                  </div>
                  <Select value={ep.rank} onChange={(e) => updateEsports(i, "rank", e.target.value)}>
                    <option value="">— Rütbe seç —</option>
                    {(RANKS[ep.game] ?? GENERIC_RANKS).map((r) => <option key={r} value={r}>{r}</option>)}
                  </Select>
                  <Input value={ep.role} onChange={(e) => updateEsports(i, "role", e.target.value)} placeholder="Rol (ör. IGL, Duelist, Top Laner)" />
                </div>
              ))}
            </div>
          </div>

          {error && (
            <div className="px-4 py-3 bg-red-50 border border-red-200 rounded-xl text-sm text-red-700">
              {error}
            </div>
          )}
          {saved && (
            <div className="px-4 py-3 bg-emerald-50 border border-emerald-200 rounded-xl text-sm text-emerald-700 font-semibold flex items-center gap-2">
              <span>✓</span> Profil kaydedildi!
            </div>
          )}

          {/* Saving the profile used to end the journey here: no link onward,
              and the only route to results was the nav bar, after finishing
              every assessment battery. Matching works from the profile alone,
              so the student is sent straight to their results and the
              assessment is offered afterwards as a refinement.
              See capstone/research/competitor_analysis.md §5.1. */}
          {savedOnce && (
            <div className="p-5 bg-brand-50 border border-brand-200 rounded-2xl flex flex-col sm:flex-row items-start sm:items-center gap-4">
              <div className="flex-1">
                <p className="font-semibold text-brand-900">Eşleştirmen hazır</p>
                <p className="text-sm text-brand-700 mt-0.5">
                  Profilindeki akademik, finansal ve vize bilgileriyle hesaplandı.
                  Daha sonra envanteri tamamlayarak listeyi keskinleştirebilirsin.
                </p>
              </div>
              <a href="/results" className="btn-primary shrink-0">
                Sonuçlarımı Gör →
              </a>
            </div>
          )}

          <div className="flex gap-3 justify-between">
            <button type="button" onClick={prev} className="btn-secondary">
              ← Geri
            </button>
            <button
              type="button"
              onClick={handleSave}
              disabled={saving}
              className="btn-primary"
            >
              {saving ? "Kaydediliyor…" : "Profili Kaydet ✓"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
