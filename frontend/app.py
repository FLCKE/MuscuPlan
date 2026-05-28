import io
import os
import re
import uuid
from datetime import datetime

import requests
import streamlit as st
from fpdf import FPDF

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="MuscuAuto — Planning Gym IA",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title { font-size: 2.4rem; font-weight: 900; color: #FF4B4B; letter-spacing: -1px; }
    .subtitle { color: #888; font-size: 0.95rem; margin-bottom: 1rem; }

    .day-card {
        background: linear-gradient(135deg, #1e1e2e 0%, #252540 100%);
        border-radius: 14px;
        padding: 1.2rem 1.4rem;
        border-left: 5px solid #FF4B4B;
        margin-bottom: 0.8rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
    }
    .day-title {
        font-size: 1.15rem; font-weight: 800;
        color: #FF4B4B; margin-bottom: 0.3rem;
    }
    .day-subtitle {
        font-size: 0.82rem; color: #aaa; margin-bottom: 0.6rem;
    }
    .rest-card {
        background: #1a1a2a;
        border-left-color: #444;
        opacity: 0.75;
    }
    .summary-card {
        background: linear-gradient(135deg, #1a2a1a 0%, #1e2e1e 100%);
        border-radius: 14px;
        padding: 1.2rem 1.4rem;
        border-left: 5px solid #4CAF50;
        margin-bottom: 0.8rem;
    }
    .badge {
        display: inline-block;
        background: #FF4B4B22; color: #FF4B4B;
        padding: 2px 10px; border-radius: 20px;
        font-size: 0.78rem; margin: 2px; font-weight: 600;
    }
    .badge-green {
        background: #4CAF5022; color: #4CAF50;
    }
    .stTabs [data-baseweb="tab"] { font-size: 0.92rem; font-weight: 600; }
    div[data-testid="stExpander"] { border: 1px solid #333 !important; border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)


# ── Session state ─────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "session_id": str(uuid.uuid4()),
        "chat_history": [],
        "plan_result": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ── Sidebar ───────────────────────────────────────────────────────────────────
def render_sidebar() -> dict:
    with st.sidebar:
        st.markdown("## 👤 Mon Profil")
        name = st.text_input("Prénom", value="Alex", key="name")
        col1, col2 = st.columns(2)
        with col1:
            age = st.number_input("Âge", 16, 80, 25, key="age")
        with col2:
            weight = st.number_input("Poids (kg)", 40.0, 200.0, 75.0, 0.5, key="weight")
        height = st.number_input("Taille (cm)", 140, 220, 175, key="height")

        st.markdown("---")
        st.markdown("### 🎯 Objectif")
        goal_map = {
            "Perte de poids": "perte_de_poids",
            "Prise de masse": "prise_de_masse",
            "Endurance / Cardio": "endurance",
            "Maintien": "maintien",
        }
        goal_label = st.selectbox("Objectif principal", list(goal_map.keys()), key="goal")

        level_map = {
            "Débutant (< 6 mois)": "debutant",
            "Intermédiaire (6 mois - 2 ans)": "intermediaire",
            "Avancé (> 2 ans)": "avance",
        }
        level_label = st.selectbox("Niveau", list(level_map.keys()), key="level")
        gym_days = st.slider("Jours de salle / semaine", 2, 6, 4, key="gym_days")

        st.markdown("### 🏋️ Équipement")
        equipment_options = [
            "haltères", "barres olympiques", "machines guidées",
            "câbles", "banc de musculation", "barre de traction",
            "corde à sauter", "kettlebells",
        ]
        equipment = st.multiselect(
            "Équipement disponible", equipment_options,
            default=["haltères", "barres olympiques", "machines guidées", "banc de musculation"],
            key="equipment",
        )

        return {
            "name": name,
            "age": int(age),
            "weight_kg": float(weight),
            "height_cm": float(height),
            "fitness_goal": goal_map[goal_label],
            "fitness_level": level_map[level_label],
            "gym_days_per_week": int(gym_days),
            "available_equipment": equipment if equipment else ["haltères"],
        }


# ── API ───────────────────────────────────────────────────────────────────────
def api_health() -> dict | None:
    try:
        r = requests.get(f"{BACKEND_URL}/health", timeout=5)
        return r.json() if r.ok else None
    except Exception:
        return None

def api_generate_plan(profile: dict) -> dict | None:
    try:
        payload = {"profile": profile, "session_id": st.session_state.session_id}
        r = requests.post(f"{BACKEND_URL}/plan", json=payload, timeout=900)
        if r.ok:
            return r.json()
        st.error(f"Erreur API: {r.status_code} — {r.text[:200]}")
    except requests.exceptions.Timeout:
        st.error("⏱️ Timeout (15 min). Le backend tourne peut-être encore — attendez puis rechargez. Conseil : utilisez `llama3.2:1b` pour aller plus vite.")
    except Exception as e:
        st.error(f"Erreur de connexion: {e}")
    return None

def api_chat(message: str) -> str:
    try:
        payload = {
            "message": message,
            "session_id": st.session_state.session_id,
            "history": [{"role": m["role"], "content": m["content"]}
                        for m in st.session_state.chat_history[-6:]],
        }
        r = requests.post(f"{BACKEND_URL}/chat", json=payload, timeout=120)
        if r.ok:
            return r.json().get("response", "Pas de réponse.")
        return f"Erreur: {r.status_code}"
    except Exception as e:
        return f"Erreur de connexion: {e}"

def api_get_logs() -> list:
    try:
        r = requests.get(f"{BACKEND_URL}/logs?limit=30", timeout=10)
        return r.json().get("logs", []) if r.ok else []
    except Exception:
        return []


# ── Helpers affichage ─────────────────────────────────────────────────────────
def strip_agent_reasoning(text: str) -> str:
    """Filet de sécurité : retire les traces de raisonnement agent si présentes."""
    match = re.search(r'(?i)final answer\s*:\s*', text)
    if match:
        return text[match.end():].strip()
    skip = ("thought:", "action:", "action input:", "observation:",
            "i will ", "don't worry", "je vais ", "je dois ")
    lines = []
    for line in text.splitlines():
        if any(line.strip().lower().startswith(p) for p in skip):
            continue
        lines.append(line)
    return "\n".join(lines).strip()

DAYS_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
DAY_ICONS = ["💪", "🔥", "⚡", "🏋️", "💥", "🧘", "😴"]
REST_WORDS = ["repos", "rest", "récupération", "stretching", "marche"]

def split_by_day(text: str) -> list[dict]:
    """Découpe le texte en blocs par jour."""
    pattern = r'(?i)(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)'
    parts = re.split(pattern, text)
    days = []
    i = 1
    while i < len(parts) - 1:
        day_name = parts[i].capitalize()
        content = parts[i + 1].strip() if i + 1 < len(parts) else ""
        is_rest = any(w in content.lower()[:80] for w in REST_WORDS)
        days.append({"day": day_name, "content": content, "is_rest": is_rest})
        i += 2
    return days

def render_workout_tab(workout_text: str):
    """Affiche le planning gym avec une carte par jour."""
    days = split_by_day(workout_text)

    if not days:
        # Fallback : affichage markdown brut
        st.markdown(workout_text)
        return

    # Métriques rapides
    training_days = sum(1 for d in days if not d["is_rest"])
    rest_days = len(days) - training_days
    c1, c2, c3 = st.columns(3)
    c1.metric("🏋️ Séances", training_days)
    c2.metric("🧘 Repos", rest_days)
    c3.metric("📅 Jours planifiés", len(days))
    st.divider()

    for i, d in enumerate(days):
        icon = DAY_ICONS[i % len(DAY_ICONS)]
        is_rest = d["is_rest"]
        card_class = "rest-card" if is_rest else "day-card"
        badge_label = "Repos actif" if is_rest else "Entraînement"
        badge_class = "" if is_rest else "badge"

        with st.expander(f"{icon} **{d['day']}** — {'Repos / Récupération' if is_rest else 'Entraînement'}", expanded=not is_rest):
            st.markdown(d["content"])

def render_summary_tab(summary_text: str):
    """Affiche le résumé de semaine."""
    st.markdown(summary_text)


# ── Génération PDF ────────────────────────────────────────────────────────────
def generate_pdf(profile: dict, workout_text: str, summary_text: str) -> bytes:
    LM = 15       # marge gauche
    RM = 15       # marge droite
    PW = 210      # largeur page A4
    W  = PW - LM - RM   # 180 mm de largeur utile

    pdf = FPDF()
    pdf.set_margins(LM, 10, RM)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # ── Page de garde ────────────────────────────────────────────────────────
    pdf.set_fill_color(255, 75, 75)
    pdf.rect(0, 0, PW, 45, "F")

    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(LM, 10)
    pdf.cell(W, 12, "MUSCUAUTO", align="C", ln=1)

    pdf.set_font("Helvetica", "", 13)
    pdf.set_x(LM)
    pdf.cell(W, 8, "Planning Gym Personnalise - Agent IA", align="C", ln=1)

    pdf.set_font("Helvetica", "", 9)
    pdf.set_x(LM)
    pdf.cell(W, 6, _clean_text(f"Genere le {datetime.now().strftime('%d/%m/%Y a %H:%M')}"), align="C", ln=1)

    # ── Profil ───────────────────────────────────────────────────────────────
    pdf.set_xy(LM, 55)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(255, 75, 75)
    pdf.cell(W, 8, "Profil Athlete", ln=1)

    pdf.set_draw_color(255, 75, 75)
    pdf.set_line_width(0.5)
    pdf.line(LM, pdf.get_y(), PW - RM, pdf.get_y())
    pdf.ln(4)

    goal_labels = {
        "perte_de_poids": "Perte de poids",
        "prise_de_masse": "Prise de masse",
        "endurance": "Endurance / Cardio",
        "maintien": "Maintien",
    }
    level_labels = {
        "debutant": "Debutant",
        "intermediaire": "Intermediaire",
        "avance": "Avance",
    }

    infos = [
        ("Nom",              profile.get("name", "-")),
        ("Age",              f"{profile.get('age', '-')} ans"),
        ("Poids / Taille",   f"{profile.get('weight_kg', '-')} kg / {profile.get('height_cm', '-')} cm"),
        ("Objectif",         goal_labels.get(profile.get("fitness_goal", ""), "-")),
        ("Niveau",           level_labels.get(profile.get("fitness_level", ""), "-")),
        ("Seances/semaine",  str(profile.get("gym_days_per_week", "-"))),
        ("Equipement",       ", ".join(profile.get("available_equipment", []))),
    ]

    COL_LABEL = 55
    COL_VALUE = W - COL_LABEL
    for lbl, val in infos:
        pdf.set_x(LM)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(COL_LABEL, 7, _clean_text(lbl + " :"))
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(COL_VALUE, 7, _clean_text(val), ln=1)

    pdf.ln(4)

    # ── Planning Gym ─────────────────────────────────────────────────────────
    pdf.add_page()
    _pdf_section_title(pdf, "Programme d'Entrainement de la Semaine", W)

    days = split_by_day(workout_text)
    if days:
        for d in days:
            _pdf_day_block(pdf, d["day"], d["content"], d["is_rest"], W)
    else:
        _pdf_body_text(pdf, workout_text, W)

    # ── Résumé Semaine ────────────────────────────────────────────────────────
    pdf.add_page()
    _pdf_section_title(pdf, "Resume de la Semaine", W)
    _pdf_body_text(pdf, summary_text, W)

    return bytes(pdf.output())


def _pdf_section_title(pdf: FPDF, title: str, w: int):
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(255, 75, 75)
    pdf.cell(w, 10, _clean_text(title), ln=1)
    pdf.set_draw_color(255, 75, 75)
    pdf.set_line_width(0.5)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(5)
    pdf.set_text_color(50, 50, 50)


def _pdf_day_block(pdf: FPDF, day_name: str, content: str, is_rest: bool, w: int):
    if pdf.get_y() > 240:
        pdf.add_page()

    r, g, b = (160, 160, 160) if is_rest else (255, 75, 75)
    pdf.set_fill_color(r, g, b)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    label = "Repos / Recuperation" if is_rest else "Entrainement"
    pdf.set_x(pdf.l_margin)
    pdf.cell(w, 8, _clean_text(f"  {day_name}  -  {label}"), fill=True, ln=1)
    pdf.ln(1)

    pdf.set_x(pdf.l_margin)
    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(w, 5, _clean_text(content))
    pdf.ln(3)


def _pdf_body_text(pdf: FPDF, text: str, w: int):
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(60, 60, 60)
    for line in _clean_text(text).split("\n"):
        line = line.strip()
        if not line:
            pdf.ln(2)
            continue
        if pdf.get_y() > 268:
            pdf.add_page()
        pdf.set_x(pdf.l_margin)
        if line.startswith("## "):
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(255, 75, 75)
            pdf.cell(w, 7, line[3:], ln=1)
            pdf.set_text_color(60, 60, 60)
            pdf.set_font("Helvetica", "", 9)
        elif line.startswith("# "):
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(255, 75, 75)
            pdf.cell(w, 8, line[2:], ln=1)
            pdf.set_text_color(60, 60, 60)
            pdf.set_font("Helvetica", "", 9)
        else:
            pdf.multi_cell(w, 5, line)


def _clean_text(text: str) -> str:
    """Supprime les caractères non-latin1 pour fpdf."""
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)   # bold markdown
    text = re.sub(r'\*(.*?)\*', r'\1', text)         # italic
    # Remplace les caractères spéciaux courants
    replacements = {
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "à": "a", "â": "a", "ä": "a",
        "ù": "u", "û": "u", "ü": "u",
        "î": "i", "ï": "i",
        "ô": "o", "ö": "o",
        "ç": "c", "œ": "oe", "æ": "ae",
        "É": "E", "È": "E", "Ê": "E",
        "À": "A", "Â": "A",
        "Ù": "U", "Û": "U",
        "Î": "I", "Ô": "O",
        "Ç": "C", "–": "-", "—": "-",
        "«": '"', "»": '"', "’": "'", "‘": "'",
        "×": "x", "→": "->", "•": "-",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    # Supprime tout ce qui reste hors latin-1
    return text.encode("latin-1", errors="ignore").decode("latin-1")


# ── App principale ────────────────────────────────────────────────────────────
profile = render_sidebar()

st.markdown('<p class="main-title">🏋️ MuscuAuto</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="subtitle">Agent IA · Planning gym personnalisé · Propulsé par Ollama + CrewAI + RAG</p>',
    unsafe_allow_html=True,
)

health = api_health()
if health:
    c1, c2, c3 = st.columns(3)
    c1.metric("Backend", "✅ En ligne")
    c2.metric("Modèle LLM", health.get("ollama_model", "—"))
    c3.metric("Documents RAG", health.get("chroma_documents", 0))
else:
    st.warning("⚠️ Backend non disponible — lancez `python -m uvicorn main:app --reload --port 8000`")

st.divider()

tab_plan, tab_workout, tab_summary, tab_chat, tab_logs = st.tabs([
    "🚀 Générer",
    "🏋️ Planning Gym",
    "📅 Résumé Semaine",
    "💬 Chat IA",
    "📊 Audit",
])

# ── Tab 1 : Générer ───────────────────────────────────────────────────────────
with tab_plan:
    st.markdown("### Générer mon planning de gym")
    st.markdown(
        f"**Profil :** {profile['name']} · {profile['fitness_goal'].replace('_', ' ').title()} "
        f"· Niveau {profile['fitness_level']} · {profile['gym_days_per_week']} jours/semaine"
    )

    if st.button("🤖 Générer mon planning", type="primary", disabled=not health, use_container_width=True):
        with st.spinner("Le coach IA prépare ton programme… ⚙️  Selon le modèle et la machine, cela peut prendre 5 à 15 min. Ne fermez pas cette page."):
            result = api_generate_plan(profile)
            if result:
                st.session_state.plan_result = result
                st.session_state.session_id = result.get("session_id", st.session_state.session_id)
                st.success("✅ Planning généré ! Consultez les onglets **Planning Gym** et **Résumé Semaine**.")
                st.balloons()

    if not health:
        st.info("Lancez d'abord le backend avec `python -m uvicorn main:app --reload --port 8000`")

    with st.expander("ℹ️ Comment ça marche ?"):
        st.markdown("""
**Architecture multi-agents (CrewAI) :**

1. **Coach Sportif** — conçoit un programme d'entraînement sur 7 jours via la base RAG
2. **Coordinateur** — génère le résumé de semaine : bilan, objectifs, conseils de progression

**Stack :** Ollama · ChromaDB · CrewAI · FastAPI · Streamlit
        """)

# ── Tab 2 : Planning Gym ──────────────────────────────────────────────────────
with tab_workout:
    st.markdown("### 🏋️ Programme d'Entraînement")
    if st.session_state.plan_result:
        workout_text = strip_agent_reasoning(st.session_state.plan_result.get("workout_plan", ""))
        if workout_text:
            render_workout_tab(workout_text)
        else:
            st.info("Programme inclus dans le résumé — consultez l'onglet Résumé Semaine.")
    else:
        st.info("👈 Générez d'abord votre planning dans l'onglet **🚀 Générer**.")

# ── Tab 3 : Résumé Semaine ────────────────────────────────────────────────────
with tab_summary:
    st.markdown("### 📅 Résumé de la Semaine")
    if st.session_state.plan_result:
        result = st.session_state.plan_result
        st.caption(f"Généré le : {result.get('generated_at', '—')} · Session : {result.get('session_id', '—')[:8]}…")

        summary = strip_agent_reasoning(result.get("weekly_summary", ""))
        if summary:
            render_summary_tab(summary)

        st.divider()
        st.markdown("#### 📥 Exporter")
        if st.button("📄 Générer le PDF", type="primary"):
            with st.spinner("Création du PDF…"):
                try:
                    pdf_bytes = generate_pdf(
                        profile=profile,
                        workout_text=result.get("workout_plan", ""),
                        summary_text=result.get("weekly_summary", ""),
                    )
                    fname = f"planning_{profile['name'].lower()}_{datetime.now().strftime('%Y%m%d')}.pdf"
                    st.download_button(
                        label="💾 Télécharger le PDF",
                        data=pdf_bytes,
                        file_name=fname,
                        mime="application/pdf",
                        type="primary",
                    )
                    st.success("PDF prêt !")
                except Exception as e:
                    st.error(f"Erreur PDF : {e}")
    else:
        st.info("👈 Générez d'abord votre planning dans l'onglet **🚀 Générer**.")

# ── Tab 4 : Chat ──────────────────────────────────────────────────────────────
with tab_chat:
    st.markdown("### 💬 Chat avec l'Agent IA")
    st.caption("Posez des questions sur les **exercices**, les **groupes musculaires**, la **technique** et la **récupération**. L'agent répond uniquement depuis sa base de connaissances fitness.")

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ex : Quels exercices pour les épaules ? Comment faire un squat ?"):
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Recherche…"):
                response = api_chat(prompt)
            st.markdown(response)
            st.session_state.chat_history.append({"role": "assistant", "content": response})

    if st.session_state.chat_history:
        if st.button("🗑️ Effacer l'historique"):
            st.session_state.chat_history = []
            st.rerun()

# ── Tab 5 : Audit ─────────────────────────────────────────────────────────────
with tab_logs:
    st.markdown("### 📊 Audit & Gouvernance")
    st.caption("Traçabilité complète des actions")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Rafraîchir"):
            st.rerun()
    with col2:
        if st.button("📑 Réindexer RAG"):
            try:
                r = requests.post(f"{BACKEND_URL}/index", timeout=60)
                st.success(f"Réindexation : {r.json().get('chunks_indexed', 0)} chunks") if r.ok else st.error("Erreur")
            except Exception as e:
                st.error(str(e))

    logs = api_get_logs()
    if logs:
        import pandas as pd
        import json
        df = pd.DataFrame(logs)
        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
            df["session_id"] = df["session_id"].str[:8] + "…"
            st.dataframe(df[["timestamp", "session_id", "action"]], use_container_width=True, hide_index=True)
            with st.expander("JSON détaillé"):
                st.code(json.dumps(logs[:10], indent=2, ensure_ascii=False), language="json")
    else:
        st.info("Aucun log disponible.")

    st.markdown("---")
    st.markdown("**Session courante :**")
    st.code(st.session_state.session_id)
