from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field


class CalorieInput(BaseModel):
    weight_kg: float = Field(description="Poids en kg")
    height_cm: float = Field(description="Taille en cm")
    age: int = Field(description="Âge en années")
    goal: str = Field(description="perte_de_poids | prise_de_masse | maintien | endurance")
    activity_level: str = Field(description="sedentaire | actif | tres_actif")
    gender: str = Field(default="male", description="male | female")


def _calc(weight_kg: float, height_cm: float, age: int, goal: str, activity_level: str, gender: str = "male") -> str:
    bmr = (10 * weight_kg + 6.25 * height_cm - 5 * age + (5 if gender == "male" else -161))
    tdee = bmr * {"sedentaire": 1.2, "actif": 1.55, "tres_actif": 1.725}.get(activity_level, 1.55)
    target = tdee + {"perte_de_poids": -500, "prise_de_masse": 300, "maintien": 0, "endurance": 200}.get(goal, 0)
    protein_g = weight_kg * (2.2 if goal == "prise_de_masse" else 1.8)
    fat_g = target * 0.25 / 9
    carbs_g = (target - protein_g * 4 - fat_g * 9) / 4
    return (
        f"BMR: {int(bmr)} kcal | TDEE: {int(tdee)} kcal | Objectif ({goal}): {int(target)} kcal/jour\n"
        f"Protéines: {int(protein_g)}g | Glucides: {int(carbs_g)}g | Lipides: {int(fat_g)}g\n"
        f"Répartition: PDJ {int(target*0.25)} kcal | Déj {int(target*0.40)} kcal | Dîner {int(target*0.30)} kcal"
    )


calorie_calculator = StructuredTool.from_function(
    func=_calc,
    name="calorie_calculator",
    description=(
        "Calcule les besoins caloriques journaliers et macronutriments via Mifflin-St Jeor. "
        "goal: perte_de_poids | prise_de_masse | maintien | endurance. "
        "activity_level: sedentaire | actif | tres_actif."
    ),
    args_schema=CalorieInput,
)
