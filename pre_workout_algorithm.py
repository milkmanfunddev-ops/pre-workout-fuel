"""
Pre-Workout Fueling Plan Algorithm

Generates personalized pre-workout fueling plans for endurance athletes based on:
- Athlete weight and pre-workout timing window
- Allergen exclusions and dietary preferences
- Category diversity rules to prevent repetitive meals
"""

import os
import re
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Constants
BANANA_CARBS = 27  # grams
SPORTS_DRINK_CARBS = 17  # grams
LBS_TO_KG = 2.205
MIN_TO_HOURS = 60

# Tier distribution percentages
TIER_DISTRIBUTIONS = {
    'three_tier': {'meal': 0.60, 'snack': 0.30, 'top_off': 0.10},
    'two_tier': {'snack': 0.75, 'top_off': 0.25},
    'one_tier': {'top_off': 1.0}
}

# Timing thresholds (minutes)
MEAL_THRESHOLD = 105  # Need at least 1.75 hours for 3-tier plan
SNACK_THRESHOLD = 30

# Exempt categories that can repeat across tiers
EXEMPT_CATEGORIES = {'Quick Grab'}


@dataclass
class AddOn:
    """Represents an add-on item (banana or sports drink)"""
    name: str
    portion: str
    carbs: float


@dataclass
class Tier:
    """Represents a single eating occasion tier"""
    tier_name: str  # "Meal", "Snack", or "Top-off"
    time_window: str  # "1.5-3 hours", "30-90 min", "< 30 min"
    minutes_before: int  # When to consume
    formula_name: str
    base_category: str
    servings: float
    portion_description: str
    carbs: float
    protein: float
    fat: float
    sodium: float
    add_ons: List[AddOn] = field(default_factory=list)


@dataclass
class FuelingPlan:
    """Complete pre-workout fueling plan"""
    athlete_weight_kg: float
    pre_workout_window_hours: float
    total_carb_budget: float
    tiers: List[Tier]
    actual_total_carbs: float
    notes: List[str] = field(default_factory=list)


class PreWorkoutAlgorithm:
    """Pre-workout fueling plan generator"""

    def __init__(self):
        """Initialize Supabase client"""
        supabase_url = os.getenv("SUPABASE_URL")
        supabase_key = os.getenv("SUPABASE_KEY")

        if not supabase_url or not supabase_key:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in .env file")

        self.supabase: Client = create_client(supabase_url, supabase_key)

    def generate_plan(
        self,
        athlete_weight_lbs: float,
        minutes_before_workout: int,
        allergens: Optional[List[str]] = None,
        excluded_categories: Optional[List[str]] = None
    ) -> FuelingPlan:
        """
        Generate a personalized pre-workout fueling plan.

        Args:
            athlete_weight_lbs: Athlete's weight in pounds
            minutes_before_workout: Minutes until workout starts
            allergens: List of allergens to exclude (e.g., ["Gluten", "Peanut"])
            excluded_categories: Additional base categories to exclude

        Returns:
            FuelingPlan object with complete fueling recommendations
        """
        allergens = allergens or []
        excluded_categories = excluded_categories or []

        # Step 1: Calculate total carb budget
        athlete_kg = athlete_weight_lbs / LBS_TO_KG
        window_hours = minutes_before_workout / MIN_TO_HOURS
        total_carb_budget = athlete_kg * window_hours

        # Step 2: Determine active tiers
        tiers_config = self._determine_tiers(minutes_before_workout)

        # Step 3: Distribute carb budget across tiers
        carb_targets = self._distribute_carbs(total_carb_budget, tiers_config)

        # Step 4: Select formulas for each tier
        tiers = []
        used_categories = set()
        used_add_ons = set()  # Track add-ons used across tiers
        actual_total_carbs = 0
        notes = []

        for tier_config in tiers_config:
            tier_name = tier_config['name']
            time_window = tier_config['time_window']
            minutes_before = tier_config['minutes_before']
            carb_target = carb_targets[tier_name.lower().replace('-', '_')]

            # Get available formulas for this tier
            formulas = self._get_formulas(
                time_window=time_window,
                allergens=allergens,
                excluded_categories=list(used_categories | set(excluded_categories))
            )

            if not formulas:
                notes.append(f"Warning: No formulas available for {tier_name} tier after filtering")
                continue

            # Select best-matching formula based on how well it fits the carb target
            formula = self._select_best_formula(formulas, carb_target, used_add_ons)

            # Calculate servings and add-ons (pass used add-ons to prevent repetition)
            tier_result = self._calculate_tier(formula, carb_target, used_add_ons)

            # Track used category (unless exempt)
            if formula['base_category'] not in EXEMPT_CATEGORIES:
                used_categories.add(formula['base_category'])

            # Track used add-ons
            for addon in tier_result['add_ons']:
                used_add_ons.add(addon.name)

            # Create tier object
            tier = Tier(
                tier_name=tier_name,
                time_window=time_window,
                minutes_before=minutes_before,
                formula_name=formula['name'],
                base_category=formula['base_category'],
                servings=tier_result['servings'],
                portion_description=tier_result['portion_description'],
                carbs=tier_result['carbs'],
                protein=tier_result['protein'],
                fat=tier_result['fat'],
                sodium=tier_result['sodium'],
                add_ons=tier_result['add_ons']
            )

            tiers.append(tier)
            actual_total_carbs += tier_result['carbs']

        # Create final plan
        plan = FuelingPlan(
            athlete_weight_kg=athlete_kg,
            pre_workout_window_hours=window_hours,
            total_carb_budget=total_carb_budget,
            tiers=tiers,
            actual_total_carbs=actual_total_carbs,
            notes=notes
        )

        return plan

    def _determine_tiers(self, minutes_before: int) -> List[Dict[str, Any]]:
        """Determine which tiers are active based on timing."""
        if minutes_before >= MEAL_THRESHOLD:
            # Meal + Snack + Top-off
            return [
                {
                    'name': 'Meal',
                    'time_window': '1.5-3 hours',
                    'minutes_before': minutes_before
                },
                {
                    'name': 'Snack',
                    'time_window': '30-90 min',
                    'minutes_before': 60  # ~45-60 min before
                },
                {
                    'name': 'Top-off',
                    'time_window': '< 30 min',
                    'minutes_before': 10  # ~10-15 min before
                }
            ]
        elif minutes_before >= SNACK_THRESHOLD:
            # Snack + Top-off
            return [
                {
                    'name': 'Snack',
                    'time_window': '30-90 min',
                    'minutes_before': minutes_before
                },
                {
                    'name': 'Top-off',
                    'time_window': '< 30 min',
                    'minutes_before': 10
                }
            ]
        else:
            # Top-off only
            return [
                {
                    'name': 'Top-off',
                    'time_window': '< 30 min',
                    'minutes_before': minutes_before
                }
            ]

    def _distribute_carbs(
        self,
        total_budget: float,
        tiers_config: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """Distribute total carb budget across active tiers."""
        tier_count = len(tiers_config)

        if tier_count == 3:
            distribution = TIER_DISTRIBUTIONS['three_tier']
        elif tier_count == 2:
            distribution = TIER_DISTRIBUTIONS['two_tier']
        else:
            distribution = TIER_DISTRIBUTIONS['one_tier']

        return {
            tier_name: total_budget * percentage
            for tier_name, percentage in distribution.items()
        }

    def _get_formulas(
        self,
        time_window: str,
        allergens: List[str],
        excluded_categories: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Query formulas from Supabase with filtering.

        Returns list of formula dictionaries.
        """
        # Start with base query
        query = self.supabase.table('pre_workout_formulas') \
            .select('*') \
            .eq('time_window', time_window) \
            .eq('is_active', True)

        # Execute query
        response = query.execute()
        formulas = response.data

        # Filter by allergens (client-side since Supabase doesn't support array overlap negation easily)
        if allergens:
            formulas = [
                f for f in formulas
                if not any(allergen in (f.get('allergens') or []) for allergen in allergens)
            ]

        # Filter by excluded categories
        if excluded_categories:
            formulas = [
                f for f in formulas
                if f['base_category'] not in excluded_categories
            ]

        return formulas

    def _simulate_tier_result(
        self,
        formula: Dict[str, Any],
        carb_target: float,
        used_add_ons: set
    ) -> float:
        """
        Simulate what _calculate_tier would deliver for this formula.
        Returns the total carbs that would be delivered.
        """
        carbs_per_serving = float(formula['carbs_per_serving'])
        min_servings = float(formula['min_servings'])
        max_servings = float(formula['max_servings'])
        raw_servings = carb_target / carbs_per_serving

        # Step 1: Comfortable servings
        comfortable_servings = min(raw_servings, max_servings * 0.6)
        comfortable_servings = max(min_servings, round(comfortable_servings * 2) / 2)
        base_carbs = comfortable_servings * carbs_per_serving
        carb_gap = carb_target - base_carbs

        # Step 2: Try add-ons
        addon_carbs = 0
        if formula['plus_banana'] and carb_gap >= 15 and "Banana" not in used_add_ons:
            addon_carbs += BANANA_CARBS
            carb_gap -= BANANA_CARBS

        if (formula['plus_sports_drink'] and
            carb_gap >= 10 and
            'Liquid' not in formula['base_category'] and
            'Smoothie' not in formula['base_category'] and
            "Sports Drink" not in used_add_ons):
            addon_carbs += SPORTS_DRINK_CARBS
            carb_gap -= SPORTS_DRINK_CARBS

        # Step 3: Scale up if gap still large
        if carb_gap > 30 or (carb_gap / carb_target) > 0.25:
            test_servings = min(raw_servings, max_servings)
            test_servings = round(test_servings * 2) / 2
            test_carbs = test_servings * carbs_per_serving

            test_total_with_addons = test_carbs + addon_carbs
            test_gap_with_addons = carb_target - test_total_with_addons
            test_gap_no_addons = carb_target - test_carbs

            if abs(test_gap_with_addons) < abs(carb_gap) or abs(test_gap_no_addons) < abs(carb_gap):
                base_carbs = test_carbs
                # Re-evaluate add-ons
                if abs(test_gap_no_addons) < abs(test_gap_with_addons):
                    addon_carbs = 0

        return base_carbs + addon_carbs

    def _select_best_formula(
        self,
        formulas: List[Dict[str, Any]],
        carb_target: float,
        used_add_ons: set
    ) -> Dict[str, Any]:
        """
        Select the formula that best matches the carb target.
        Simulates actual tier calculation for accurate scoring.
        """
        if not formulas:
            raise ValueError("No formulas available to select from")

        if len(formulas) == 1:
            return formulas[0]

        best_formula = None
        best_error = 999999

        for formula in formulas:
            # Simulate what this formula would actually deliver
            delivered_carbs = self._simulate_tier_result(formula, carb_target, used_add_ons)

            # Score based on accuracy
            error = abs(delivered_carbs - carb_target)

            if error < best_error:
                best_error = error
                best_formula = formula

        return best_formula

    def _calculate_tier(
        self,
        formula: Dict[str, Any],
        carb_target: float,
        used_add_ons: set
    ) -> Dict[str, Any]:
        """
        Calculate servings and add-ons for a formula to hit carb target.

        Args:
            formula: Formula dictionary from database
            carb_target: Target carbs for this tier
            used_add_ons: Set of add-on names already used in previous tiers

        Returns dict with servings, portion_description, carbs, protein, fat, sodium, and add_ons.
        """
        # Use explicit nutrition columns
        carbs_per_serving = float(formula['carbs_per_serving'])
        protein_per_serving = float(formula['protein_per_serving'])
        fat_per_serving = float(formula['fat_per_serving'])
        sodium_per_serving = float(formula['sodium_mg'])

        # Calculate raw servings needed
        raw_servings = carb_target / carbs_per_serving

        max_servings = float(formula['max_servings'])
        min_servings = float(formula['min_servings'])

        add_ons = []

        # Strategy: comfortable servings → add-ons → scale up if gap still too large

        # Step 1: Start with comfortable servings (60% of max)
        comfortable_servings = min(raw_servings, max_servings * 0.6)  # 60% of max
        comfortable_servings = max(min_servings, round(comfortable_servings * 2) / 2)  # Round to 0.5, respect min

        base_carbs = comfortable_servings * carbs_per_serving
        carb_gap = carb_target - base_carbs

        # Step 2: Try add-ons first
        # Add banana if available, gap is significant (>15g), AND not already used
        if (formula['plus_banana'] and
            carb_gap >= 15 and
            "Banana" not in used_add_ons):
            add_ons.append(AddOn(
                name="Banana",
                portion="1 medium banana",
                carbs=BANANA_CARBS
            ))
            carb_gap -= BANANA_CARBS

        # Add sports drink if available, gap still exists (>10g), not a liquid-based formula, AND not already used
        if (formula['plus_sports_drink'] and
            carb_gap >= 10 and
            'Liquid' not in formula['base_category'] and
            'Smoothie' not in formula['base_category'] and
            "Sports Drink" not in used_add_ons):
            add_ons.append(AddOn(
                name="Sports Drink",
                portion="8 oz sports drink",
                carbs=SPORTS_DRINK_CARBS
            ))
            carb_gap -= SPORTS_DRINK_CARBS

        # Step 3: If gap is STILL too large after add-ons, nudge servings toward max
        if carb_gap > 30 or (carb_gap / carb_target) > 0.25:
            # Try scaling up to max servings
            test_servings = min(raw_servings, max_servings)
            test_servings = round(test_servings * 2) / 2
            test_carbs = test_servings * carbs_per_serving

            # Calculate what the gap would be with higher servings + existing add-ons
            add_on_carbs = sum(addon.carbs for addon in add_ons)
            test_total_with_addons = test_carbs + add_on_carbs
            test_gap_with_addons = carb_target - test_total_with_addons

            # Also calculate gap with higher servings alone (no add-ons)
            test_gap_no_addons = carb_target - test_carbs

            # Use higher servings if it closes the gap
            if abs(test_gap_with_addons) < abs(carb_gap) or abs(test_gap_no_addons) < abs(carb_gap):
                comfortable_servings = test_servings
                base_carbs = test_carbs

                # Re-evaluate: keep add-ons or remove them?
                # Keep whichever option is closer to target
                if abs(test_gap_no_addons) < abs(test_gap_with_addons):
                    # Better without add-ons - remove them
                    add_ons = []
                    carb_gap = test_gap_no_addons
                else:
                    # Better with add-ons - keep them
                    carb_gap = test_gap_with_addons

        # Final servings
        final_servings = comfortable_servings

        # Calculate actual macros
        base_carbs = final_servings * carbs_per_serving
        base_protein = final_servings * protein_per_serving
        base_fat = final_servings * fat_per_serving
        base_sodium = final_servings * sodium_per_serving

        add_on_carbs = sum(addon.carbs for addon in add_ons)
        # Add-ons (banana, sports drink) have minimal protein/fat/sodium
        add_on_protein = 1 * len([a for a in add_ons if a.name == "Banana"])  # 1g protein per banana
        add_on_sodium = 1 * len([a for a in add_ons if a.name == "Banana"]) + 100 * len([a for a in add_ons if a.name == "Sports Drink"])

        total_carbs = base_carbs + add_on_carbs
        total_protein = base_protein + add_on_protein
        total_fat = base_fat
        total_sodium = base_sodium + add_on_sodium

        # Generate portion description
        portion_description = self._generate_portion_description(
            formula['serving_unit'],
            final_servings
        )

        return {
            'servings': final_servings,
            'portion_description': portion_description,
            'carbs': total_carbs,
            'protein': total_protein,
            'fat': total_fat,
            'sodium': total_sodium,
            'add_ons': add_ons
        }

    def _extract_carbs(self, serving_unit: str) -> float:
        """Extract carb amount from serving unit string."""
        # Look for pattern like "~25g carbs" or "(~25g carbs)"
        match = re.search(r'~?(\d+(?:\.\d+)?)g?\s*carbs?', serving_unit, re.IGNORECASE)
        if match:
            return float(match.group(1))
        return 0

    def _generate_portion_description(self, serving_unit: str, servings: float) -> str:
        """
        Generate human-readable portion description by multiplying serving_unit.

        Example: "1 slice toast + 0.5 tbsp jam" with 2 servings -> "2 slices toast + 1 tbsp jam"
        """
        if servings == 1:
            # Remove the carbs portion for display
            return re.sub(r'\s*\(~\d+g.*?\)', '', serving_unit)

        # Parse the serving unit to extract quantities
        # This is a simplified version - might need refinement
        parts = serving_unit.split('+')
        scaled_parts = []

        for part in parts:
            part = part.strip()
            # Look for number at start
            match = re.match(r'([\d.]+)\s+(.+)', part)
            if match:
                quantity = float(match.group(1))
                rest = match.group(2)
                new_quantity = quantity * servings

                # Format nicely
                if new_quantity == int(new_quantity):
                    new_quantity = int(new_quantity)

                # Handle pluralization (basic)
                if 'slice' in rest and new_quantity > 1:
                    rest = rest.replace('slice', 'slices')

                scaled_parts.append(f"{new_quantity} {rest}")
            else:
                scaled_parts.append(part)

        result = ' + '.join(scaled_parts)
        # Remove carbs annotation
        result = re.sub(r'\s*\(~\d+g.*?\)', '', result)
        return result


def print_plan(plan: FuelingPlan):
    """Pretty print a fueling plan."""
    print("\n" + "="*60)
    print("PRE-WORKOUT FUELING PLAN")
    print("="*60)
    print(f"\nAthlete Weight: {plan.athlete_weight_kg:.1f} kg ({plan.athlete_weight_kg * LBS_TO_KG:.1f} lbs)")
    print(f"Pre-Workout Window: {plan.pre_workout_window_hours:.2f} hours ({plan.pre_workout_window_hours * 60:.0f} min)")
    print(f"Total Carb Budget: {plan.total_carb_budget:.1f}g")
    print(f"Actual Carbs Delivered: {plan.actual_total_carbs:.1f}g")

    print(f"\n{'EATING OCCASIONS':-^60}")

    for tier in plan.tiers:
        print(f"\n{tier.tier_name.upper()} (T-{tier.minutes_before} min)")
        print(f"  Formula: {tier.formula_name}")
        print(f"  Category: {tier.base_category}")
        print(f"  Portion: {tier.portion_description}")

        if tier.add_ons:
            print(f"  Add-ons:")
            for addon in tier.add_ons:
                print(f"    + {addon.portion} ({addon.carbs}g carbs)")

        print(f"  Macros: {tier.carbs:.1f}g C | {tier.protein:.1f}g P | {tier.fat:.1f}g F | {tier.sodium:.0f}mg Na")

    if plan.notes:
        print(f"\n{'NOTES':-^60}")
        for note in plan.notes:
            print(f"  • {note}")

    print("\n" + "="*60 + "\n")


# Example usage
if __name__ == "__main__":
    # Create algorithm instance
    algo = PreWorkoutAlgorithm()

    # Example 1: 160 lb athlete, 150 minutes before workout
    print("EXAMPLE 1: Heavy athlete, long window")
    plan1 = algo.generate_plan(
        athlete_weight_lbs=160,
        minutes_before_workout=150,
        allergens=[]
    )
    print_plan(plan1)

    # Example 2: 110 lb athlete, 75 minutes before workout
    print("\nEXAMPLE 2: Lighter athlete, medium window")
    plan2 = algo.generate_plan(
        athlete_weight_lbs=110,
        minutes_before_workout=75,
        allergens=[]
    )
    print_plan(plan2)

    # Example 3: Athlete with gluten allergy, 45 min before workout
    print("\nEXAMPLE 3: Gluten-free athlete, short window")
    plan3 = algo.generate_plan(
        athlete_weight_lbs=140,
        minutes_before_workout=45,
        allergens=["Gluten"]
    )
    print_plan(plan3)
