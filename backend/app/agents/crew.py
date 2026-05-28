import os
import re
from datetime import datetime

from crewai import Agent, Crew, LLM, Process, Task

from governance.logger import audit_log, get_logger
from models.schemas import UserProfile
from tools.rag_tool import knowledge_search

logger = get_logger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")


def _get_llm() -> LLM:
    # On utilise le prefix "openai/" pour que LiteLLM appelle /v1/chat/completions
    # (l'API OpenAI-compatible d'Ollama) au lieu de /chat/completions
    return LLM(
        model=f"openai/{OLLAMA_MODEL}",
        base_url=f"{OLLAMA_BASE_URL}/v1",
        api_key="ollama",
        temperature=0.6,
        timeout=900,
        max_tokens=4096,
    )


def _strip_agent_reasoning(text: str) -> str:
    """Supprime le raisonnement interne de l'agent (Thought/Action/Observation)
    et retourne uniquement la réponse finale (Final Answer ou contenu après)."""
    # Si "Final Answer:" est présent, on prend tout ce qui suit
    match = re.search(r'(?i)final answer\s*:\s*', text)
    if match:
        return text[match.end():].strip()

    # Sinon, on retire les blocs Thought / Action / Action Input / Observation
    lines = text.splitlines()
    skip_prefixes = (
        "thought:", "action:", "action input:", "observation:",
        "i will ", "i need to ", "don't worry",
        "je vais ", "je dois ", "je veux ",
    )
    cleaned = []
    skip_block = False
    for line in lines:
        low = line.strip().lower()
        if any(low.startswith(p) for p in skip_prefixes):
            skip_block = True
            continue
        # Reprend sur une ligne vide ou une ligne qui ressemble à du contenu réel
        if skip_block:
            if low == "" or low.startswith("#") or low.startswith("**") or low.startswith("-") or low.startswith("lundi") or low.startswith("mardi"):
                skip_block = False
            else:
                continue
        cleaned.append(line)

    result = "\n".join(cleaned).strip()
    return result if result else text.strip()


def _build_profile_context(profile: UserProfile) -> str:
    equipment = ", ".join(profile.available_equipment) if profile.available_equipment else "basique"
    return f"""
PROFIL UTILISATEUR:
- Nom: {profile.name}
- Âge: {profile.age} ans | Poids: {profile.weight_kg} kg | Taille: {profile.height_cm} cm
- Objectif: {profile.fitness_goal.value}
- Niveau: {profile.fitness_level.value}
- Séances/semaine: {profile.gym_days_per_week}
- Équipement: {equipment}
"""


def create_weekly_plan(profile: UserProfile, session_id: str) -> dict:
    logger.info(f"[{session_id}] Starting plan generation for {profile.name}")
    audit_log(session_id, "plan_start", {"name": profile.name, "goal": profile.fitness_goal.value})

    llm = _get_llm()
    profile_ctx = _build_profile_context(profile)

    # ── Agent 1: Coach Sportif ──────────────────────────────────────────────
    fitness_agent = Agent(
        role="Coach Sportif Expert",
        goal=(
            f"Créer un programme d'entraînement hebdomadaire personnalisé et progressif "
            f"pour {profile.name} en tenant compte de son objectif et niveau."
        ),
        backstory=(
            "Tu es un coach sportif certifié (BPJEPS + certifications CrossFit et musculation) "
            "avec 10 ans d'expérience. Tu maîtrises la périodisation, la technique des exercices, "
            "et l'adaptation des programmes. Tu parles et écris uniquement en français."
        ),
        tools=[knowledge_search],
        llm=llm,
        verbose=True,
        max_iter=6,
        allow_delegation=False,
    )

    # ── Agent 2: Coordinateur Planning ─────────────────────────────────────
    planner_agent = Agent(
        role="Coordinateur de Planning Sportif",
        goal=(
            "Produire un résumé clair et motivant de la semaine d'entraînement : "
            "bilan des séances, points clés, conseils de progression et objectifs de la semaine suivante."
        ),
        backstory=(
            "Tu es expert en suivi de performance sportive et en coaching de vie. "
            "Tu synthétises les programmes d'entraînement en bilans hebdomadaires clairs, "
            "percutants et motivants. Tu parles et écris uniquement en français."
        ),
        tools=[knowledge_search],
        llm=llm,
        verbose=True,
        max_iter=6,
        allow_delegation=False,
    )

    # ── Task 1: Programme d'entraînement ───────────────────────────────────
    workout_task = Task(
        description=f"""Crée un programme d'entraînement hebdomadaire complet (7 jours).

{profile_ctx}

INSTRUCTIONS:
1. Utilise knowledge_search pour trouver des exercices adaptés (ex: "exercices pectoraux", "programme jambes débutant")
2. Répartis intelligemment les groupes musculaires sur {profile.gym_days_per_week} jours de sport
3. Les jours restants sont des jours de repos actif (stretching, marche légère)

POUR CHAQUE JOUR D'ENTRAÎNEMENT, fournis:
- Groupe(s) musculaire(s) ciblé(s)
- Échauffement (5-10 min)
- 4 à 6 exercices avec: nom, séries × répétitions, temps de repos, muscles ciblés
- Retour au calme
- Durée totale estimée
- Conseil technique du jour

FORMAT: Structure ta réponse avec des sections claires par jour (Lundi à Dimanche).""",
        agent=fitness_agent,
        expected_output="Programme d'entraînement hebdomadaire structuré, jour par jour, avec exercices détaillés",
    )

    # ── Task 2: Résumé de la semaine ────────────────────────────────────────
    summary_task = Task(
        description=f"""À partir du programme d'entraînement hebdomadaire, produis un résumé de semaine complet.

{profile_ctx}

PRODUIRE:

1. **TABLEAU RÉCAPITULATIF DE LA SEMAINE**
   Jour | Type de séance | Groupes musculaires | Durée | Intensité

2. **BILAN GLOBAL**
   - Nombre total de séances: X
   - Volume total estimé (séries × exercices)
   - Groupes musculaires les plus sollicités
   - Ratio entraînement / récupération

3. **POINTS CLÉS DE LA SEMAINE**
   - 3 exercices prioritaires à bien maîtriser techniquement
   - Conseil de récupération (sommeil, hydratation, étirements)
   - Signal d'alarme (douleurs à surveiller)

4. **OBJECTIFS MESURABLES**
   - 3 objectifs concrets pour cette semaine (ex: atteindre X kg au développé couché, réduire le temps de repos à Y sec)

5. **PROGRESSION SEMAINE SUIVANTE**
   - Recommandation d'évolution (charge, volume, intensité)

Sois concis, motivant et précis.""",
        agent=planner_agent,
        context=[workout_task],
        expected_output="Résumé hebdomadaire structuré avec tableau, bilan, points clés et objectifs",
    )

    # ── Crew ────────────────────────────────────────────────────────────────
    crew = Crew(
        agents=[fitness_agent, planner_agent],
        tasks=[workout_task, summary_task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff()

    audit_log(
        session_id,
        "plan_complete",
        {"result_length": len(str(result)), "agents_used": 2},
    )
    logger.info(f"[{session_id}] Plan generation completed")

    def _extract(output) -> str:
        """Extrait uniquement la réponse finale, sans le raisonnement interne."""
        if not output:
            return ""
        # CrewAI TaskOutput a un attribut .raw avec la réponse brute finale
        raw = getattr(output, "raw", None) or str(output)
        return _strip_agent_reasoning(raw)

    return {
        "session_id": session_id,
        "workout_plan": _extract(workout_task.output),
        "weekly_summary": _extract(result),
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }
