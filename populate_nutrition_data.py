"""
Extract nutrition data from pre_workout_formulas and populate explicit columns.

Parses serving_unit strings and estimates protein, fat, and sodium based on ingredients.
"""

import re
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

# Ingredient nutrition estimates (per typical serving in the formulas)
INGREDIENT_NUTRITION = {
    # Grains & Breads
    'oats': {'protein': 3, 'fat': 1.5, 'sodium': 0},
    'cereal': {'protein': 2, 'fat': 0.5, 'sodium': 150},
    'toast': {'protein': 3, 'fat': 1, 'sodium': 150},
    'bread': {'protein': 3, 'fat': 1, 'sodium': 150},
    'bagel': {'protein': 5, 'fat': 1, 'sodium': 250},
    'rice cake': {'protein': 0.5, 'fat': 0, 'sodium': 15},

    # Spreads & Toppings
    'peanut butter': {'protein': 4, 'fat': 8, 'sodium': 75},
    'pb': {'protein': 4, 'fat': 8, 'sodium': 75},
    'jam': {'protein': 0, 'fat': 0, 'sodium': 5},
    'honey': {'protein': 0, 'fat': 0, 'sodium': 0},
    'cream cheese': {'protein': 1, 'fat': 5, 'sodium': 50},
    'raisins': {'protein': 0.5, 'fat': 0, 'sodium': 5},

    # Dairy
    'milk': {'protein': 4, 'fat': 2.5, 'sodium': 50},
    'yogurt': {'protein': 6, 'fat': 2, 'sodium': 75},

    # Other
    'granola': {'protein': 2, 'fat': 3, 'sodium': 50},
    'berries': {'protein': 0.5, 'fat': 0, 'sodium': 0},
    'banana': {'protein': 1, 'fat': 0, 'sodium': 1},
    'orange juice': {'protein': 1, 'fat': 0, 'sodium': 2},
    'oj': {'protein': 1, 'fat': 0, 'sodium': 2},

    # Sports nutrition
    'gel': {'protein': 0, 'fat': 0, 'sodium': 50},
    'chews': {'protein': 0, 'fat': 0, 'sodium': 50},
    'bar': {'protein': 2, 'fat': 3, 'sodium': 100},
}


def extract_carbs(serving_unit: str) -> float:
    """Extract carb amount from serving unit string."""
    match = re.search(r'~?(\d+(?:\.\d+)?)g?\s*carbs?', serving_unit, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return 25  # Default


def extract_fat(serving_unit: str) -> float:
    """Extract fat amount from serving unit string if present."""
    match = re.search(r'~?(\d+(?:\.\d+)?)g?\s*fat', serving_unit, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return 0  # Will estimate from ingredients


def estimate_from_ingredients(name: str, serving_unit: str) -> dict:
    """Estimate protein, fat, and sodium from formula ingredients."""
    text = (name + ' ' + serving_unit).lower()

    protein = 0
    fat = 0
    sodium = 0

    # Check for each ingredient
    for ingredient, nutrition in INGREDIENT_NUTRITION.items():
        if ingredient in text:
            protein += nutrition['protein']
            fat += nutrition['fat']
            sodium += nutrition['sodium']

    # Override fat if explicitly stated in serving_unit
    explicit_fat = extract_fat(serving_unit)
    if explicit_fat > 0:
        fat = explicit_fat

    return {
        'protein': protein,
        'fat': fat,
        'sodium': sodium
    }


def main():
    # Connect to Supabase
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    supabase = create_client(supabase_url, supabase_key)

    # Fetch all formulas
    response = supabase.table('pre_workout_formulas').select('*').execute()
    formulas = response.data

    print(f"Processing {len(formulas)} formulas...\n")

    updates = []

    for formula in formulas:
        formula_id = formula['id']
        name = formula['name']
        serving_unit = formula['serving_unit']

        # Extract carbs
        carbs = extract_carbs(serving_unit)

        # Estimate other nutrients
        estimates = estimate_from_ingredients(name, serving_unit)

        # Update record
        update_data = {
            'carbs_per_serving': carbs,
            'protein_per_serving': estimates['protein'],
            'fat_per_serving': estimates['fat'],
            'sodium_mg': estimates['sodium']
        }

        updates.append({
            'id': formula_id,
            'name': name,
            **update_data
        })

        print(f"{name}:")
        print(f"  Carbs: {carbs}g")
        print(f"  Protein: {estimates['protein']}g")
        print(f"  Fat: {estimates['fat']}g")
        print(f"  Sodium: {estimates['sodium']}mg")
        print()

        # Update in database
        supabase.table('pre_workout_formulas') \
            .update(update_data) \
            .eq('id', formula_id) \
            .execute()

    print(f"\n✅ Updated {len(updates)} formulas with nutrition data")

    # Verify
    print("\nVerifying updates...")
    response = supabase.table('pre_workout_formulas') \
        .select('name, carbs_per_serving, protein_per_serving, fat_per_serving, sodium_mg') \
        .limit(5) \
        .execute()

    print("\nSample results:")
    for row in response.data:
        print(f"  {row['name']}: {row['carbs_per_serving']}g C, {row['protein_per_serving']}g P, {row['fat_per_serving']}g F, {row['sodium_mg']}mg Na")


if __name__ == "__main__":
    main()
