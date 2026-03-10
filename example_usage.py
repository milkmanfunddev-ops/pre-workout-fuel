"""
Example usage of the Pre-Workout Fueling Algorithm

This script demonstrates various use cases for the algorithm.
"""

from pre_workout_algorithm import PreWorkoutAlgorithm, print_plan


def main():
    # Initialize the algorithm
    algo = PreWorkoutAlgorithm()

    # ========================================================================
    # Example 1: Marathon runner, eating 3 hours before race
    # ========================================================================
    print("\n" + "="*70)
    print("SCENARIO 1: Marathon Runner - 3 hours before race start")
    print("="*70)

    plan = algo.generate_plan(
        athlete_weight_lbs=145,
        minutes_before_workout=180,
        allergens=[],
        excluded_categories=[]
    )
    print_plan(plan)

    # ========================================================================
    # Example 2: Cyclist with gluten sensitivity, 90 min before ride
    # ========================================================================
    print("\n" + "="*70)
    print("SCENARIO 2: Cyclist with Gluten Sensitivity - 90 min before ride")
    print("="*70)

    plan = algo.generate_plan(
        athlete_weight_lbs=165,
        minutes_before_workout=90,
        allergens=["Gluten"],
        excluded_categories=[]
    )
    print_plan(plan)

    # ========================================================================
    # Example 3: Triathlete who dislikes oatmeal, 2.5 hours before race
    # ========================================================================
    print("\n" + "="*70)
    print("SCENARIO 3: Triathlete (no oatmeal preference) - 2.5 hours before")
    print("="*70)

    plan = algo.generate_plan(
        athlete_weight_lbs=155,
        minutes_before_workout=150,
        allergens=[],
        excluded_categories=["Oatmeal"]  # User doesn't like oatmeal
    )
    print_plan(plan)

    # ========================================================================
    # Example 4: Last-minute athlete, only 20 min before workout
    # ========================================================================
    print("\n" + "="*70)
    print("SCENARIO 4: Last-Minute Athlete - 20 min before workout")
    print("="*70)

    plan = algo.generate_plan(
        athlete_weight_lbs=130,
        minutes_before_workout=20,
        allergens=[],
        excluded_categories=[]
    )
    print_plan(plan)

    # ========================================================================
    # Example 5: Vegan athlete (exclude dairy, eggs)
    # ========================================================================
    print("\n" + "="*70)
    print("SCENARIO 5: Vegan Athlete - 60 min before workout")
    print("="*70)

    plan = algo.generate_plan(
        athlete_weight_lbs=138,
        minutes_before_workout=60,
        allergens=["Dairy"],  # Vegan = no dairy
        excluded_categories=[]
    )
    print_plan(plan)

    # ========================================================================
    # Example 6: Multiple allergies (Gluten + Peanut)
    # ========================================================================
    print("\n" + "="*70)
    print("SCENARIO 6: Multiple Allergies (Gluten + Peanut) - 120 min before")
    print("="*70)

    plan = algo.generate_plan(
        athlete_weight_lbs=150,
        minutes_before_workout=120,
        allergens=["Gluten", "Peanut"],
        excluded_categories=[]
    )
    print_plan(plan)


if __name__ == "__main__":
    main()
