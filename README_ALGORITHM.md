# Pre-Workout Fueling Algorithm

A personalized pre-workout nutrition recommendation system for endurance athletes.

## Overview

The algorithm generates customized pre-workout fueling plans based on:
- **Athlete weight** (pounds)
- **Pre-workout timing window** (minutes before workout)
- **Allergen exclusions** (optional)
- **Category preferences** (optional)

## Algorithm Logic

### 1. Carb Budget Calculation

```
Total Carb Budget (g) = Athlete Weight (kg) × Pre-Workout Window (hours)
```

- Weight conversion: `kg = lbs / 2.205`
- Time conversion: `hours = minutes / 60`

### 2. Tier Determination

The algorithm creates 1-3 eating occasions based on available time:

| Time Available | Tiers Generated | Distribution |
|---------------|-----------------|--------------|
| ≥ 90 min | Meal → Snack → Top-off | 60% / 30% / 10% |
| 30-89 min | Snack → Top-off | 75% / 25% |
| < 30 min | Top-off only | 100% |

**Timing schedule:**
- **Meal**: Consumed at T-{minutes_before} (e.g., 150 min before)
- **Snack**: Consumed at T-60 min (1 hour before)
- **Top-off**: Consumed at T-10 min (10 minutes before)

### 3. Formula Selection

For each tier, the algorithm:
1. Queries formulas matching the time window
2. Filters out allergens
3. Excludes already-used base categories (prevents repetition)
4. Selects the best-matching formula

**Category Diversity Rule:**
- Categories like "Toast / Bread", "Bagel", "Oatmeal" cannot repeat across tiers
- "Quick Grab" is exempt (can appear in multiple tiers with different items)

### 4. Portion Scaling

The algorithm uses a **70% rule** to prefer moderate portions with add-ons:

```python
if raw_servings > (max_servings × 0.7) and add_ons_available:
    base_servings = max_servings × 0.7
    # Add banana (27g carbs) and/or sports drink (17g carbs) to fill gap
else:
    base_servings = clamp(raw_servings, min_servings, max_servings)
```

**Add-on priority:**
1. Banana (27g carbs) - added first if formula supports it
2. Sports Drink (17g carbs) - added second if needed and supported

**Restrictions:**
- Max 1 banana per occasion
- No sports drink with liquid-forward formulas (Smoothie, OJ + Toast)

## Installation

```bash
# Install dependencies
pip install python-dotenv supabase

# Set up environment variables
cp .env.example .env
# Edit .env with your Supabase credentials
```

## Usage

### Basic Example

```python
from pre_workout_algorithm import PreWorkoutAlgorithm, print_plan

# Initialize algorithm
algo = PreWorkoutAlgorithm()

# Generate plan
plan = algo.generate_plan(
    athlete_weight_lbs=150,
    minutes_before_workout=120,
    allergens=["Gluten"],  # Optional
    excluded_categories=["Oatmeal"]  # Optional
)

# Display plan
print_plan(plan)
```

### API Response Structure

```python
@dataclass
class FuelingPlan:
    athlete_weight_kg: float
    pre_workout_window_hours: float
    total_carb_budget: float
    tiers: List[Tier]
    actual_total_carbs: float
    notes: List[str]

@dataclass
class Tier:
    tier_name: str  # "Meal", "Snack", "Top-off"
    time_window: str
    minutes_before: int
    formula_name: str
    base_category: str
    servings: float
    portion_description: str
    carbs: float
    add_ons: List[AddOn]

@dataclass
class AddOn:
    name: str  # "Banana" or "Sports Drink"
    portion: str
    carbs: float
```

### Example Scenarios

See `example_usage.py` for complete examples including:

1. **Marathon runner** - 3 hours before race
2. **Cyclist with gluten sensitivity** - 90 min before ride
3. **Triathlete with preferences** - 2.5 hours before race
4. **Last-minute athlete** - 20 min before workout
5. **Vegan athlete** - 60 min before workout
6. **Multiple allergies** - Gluten + Peanut exclusions

Run examples:
```bash
python example_usage.py
```

## Database Schema

The algorithm queries the `pre_workout_formulas` table:

| Column | Type | Description |
|--------|------|-------------|
| name | TEXT | Formula name (e.g., "Toast + Jam") |
| base_category | TEXT | Category for diversity tracking |
| time_window | TEXT | "< 30 min", "30-90 min", "1.5-3 hours" |
| digestion_speed | TEXT | "Fast" or "Medium" |
| allergens | TEXT[] | Array of allergen tags |
| serving_unit | TEXT | What 1x serving looks like |
| min_servings | NUMERIC | Minimum multiplier |
| max_servings | NUMERIC | Maximum multiplier |
| plus_banana | BOOLEAN | Can add banana |
| plus_sports_drink | BOOLEAN | Can add sports drink |
| notes | TEXT | Preparation guidance |

## Supported Allergens

- Gluten
- Dairy
- Peanut
- Tree Nut
- Egg
- Soy

## Base Categories

- Toast / Bread
- Bagel
- Oatmeal
- Yogurt
- Rice Cake
- Cereal
- Smoothie
- Quick Grab (Energy Gel, Energy Chews, Granola Bar)
- Liquid-Forward (OJ + Toast)

## Edge Cases Handled

1. **Very short time (<30 min)**: Top-off tier only, limited to quick options
2. **Very light athlete**: Min servings may overshoot carb target (acceptable)
3. **Very heavy athlete**: Max servings + add-ons to close gap
4. **All formulas filtered**: Returns available options with warning note
5. **Category exhaustion**: Falls back to available formulas with note

## Testing

Run the built-in test examples:

```bash
python pre_workout_algorithm.py
```

This will run 3 test scenarios and display the generated plans.

## Future Enhancements

- [ ] Smarter formula selection (best carb match, not just first available)
- [ ] Preference scoring (e.g., user rates formulas, algorithm learns)
- [ ] Hydration recommendations
- [ ] Post-workout recovery fueling
- [ ] Integration with training platforms (Strava, TrainingPeaks, etc.)
- [ ] Mobile app integration
