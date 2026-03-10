#!/usr/bin/env python3
"""
Template Nutrition Profile Analyzer

This script analyzes the nutrition profiles of pre-workout fuel templates
stored in Supabase, providing insights into macro distributions, timing
patterns, and dietary considerations.
"""

import os
import json
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure plotting style
sns.set_theme(style="whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)


class TemplateNutritionAnalyzer:
    """Analyzes nutrition profiles from Supabase templates."""

    def __init__(self):
        """Initialize Supabase client and load data."""
        self.supabase_url = os.getenv('SUPABASE_URL')
        self.supabase_key = os.getenv('SUPABASE_KEY')

        if not self.supabase_url or not self.supabase_key:
            raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in environment")

        self.client: Client = create_client(self.supabase_url, self.supabase_key)
        self.templates_df = None

    def fetch_templates(self):
        """Fetch all active templates from Supabase."""
        print("Fetching templates from Supabase...")

        response = self.client.table('templates')\
            .select('*')\
            .eq('is_active', True)\
            .execute()

        if not response.data:
            raise ValueError("No templates found in database")

        self.templates_df = pd.DataFrame(response.data)
        print(f"✓ Loaded {len(self.templates_df)} active templates")

        return self.templates_df

    def basic_statistics(self):
        """Generate basic statistical overview."""
        print("\n" + "="*60)
        print("TEMPLATE NUTRITION ANALYSIS REPORT")
        print("="*60)
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total Active Templates: {len(self.templates_df)}")

        print("\n📊 MACRO NUTRIENT STATISTICS")
        print("-" * 60)

        # Macro statistics
        macros = ['total_carbs_g', 'total_protein_g', 'total_fat_g',
                  'total_calories', 'total_sodium_mg', 'total_fluid_ml']

        stats_df = self.templates_df[macros].describe()
        print(stats_df.round(2))

        # Phase distribution
        print("\n🕐 PHASE DISTRIBUTION")
        print("-" * 60)
        phase_counts = self.templates_df['phase'].value_counts()
        for phase, count in phase_counts.items():
            pct = (count / len(self.templates_df)) * 100
            print(f"{phase:15s}: {count:3d} templates ({pct:.1f}%)")

        # Meal type distribution
        print("\n🍽️  MEAL TYPE DISTRIBUTION")
        print("-" * 60)
        meal_counts = self.templates_df['meal_type'].value_counts()
        for meal_type, count in meal_counts.items():
            pct = (count / len(self.templates_df)) * 100
            print(f"{meal_type:20s}: {count:3d} templates ({pct:.1f}%)")

        # Timing analysis
        print("\n⏰ TIMING ANALYSIS")
        print("-" * 60)
        print(f"Average timing min: {self.templates_df['timing_min_minutes'].mean():.1f} minutes")
        print(f"Average timing max: {self.templates_df['timing_max_minutes'].mean():.1f} minutes")

        timing_counts = self.templates_df['timing_window'].value_counts()
        for window, count in timing_counts.items():
            print(f"{window:20s}: {count:3d} templates")

        # Digestion speed
        print("\n⚡ DIGESTION SPEED")
        print("-" * 60)
        digestion_counts = self.templates_df['digestion_speed'].value_counts()
        for speed, count in digestion_counts.items():
            pct = (count / len(self.templates_df)) * 100
            print(f"{speed:10s}: {count:3d} templates ({pct:.1f}%)")

    def allergen_analysis(self):
        """Analyze allergen presence across templates."""
        print("\n🚫 ALLERGEN ANALYSIS")
        print("-" * 60)

        # Flatten allergen lists
        all_allergens = []
        for allergens in self.templates_df['allergens']:
            if allergens:
                all_allergens.extend(allergens)

        if all_allergens:
            allergen_counts = pd.Series(all_allergens).value_counts()
            print(f"Total templates with allergens: {(self.templates_df['allergens'].apply(len) > 0).sum()}")
            print(f"Allergen-free templates: {(self.templates_df['allergens'].apply(len) == 0).sum()}")
            print("\nAllergen frequency:")
            for allergen, count in allergen_counts.items():
                pct = (count / len(self.templates_df)) * 100
                print(f"  {allergen:15s}: {count:3d} templates ({pct:.1f}%)")
        else:
            print("No allergens found in templates")

    def diet_compatibility_analysis(self):
        """Analyze dietary restriction compatibility."""
        print("\n🥗 DIETARY COMPATIBILITY")
        print("-" * 60)

        # Flatten diet exclusions
        all_excluded_diets = []
        for diets in self.templates_df['excluded_diets']:
            if diets:
                all_excluded_diets.extend(diets)

        if all_excluded_diets:
            diet_counts = pd.Series(all_excluded_diets).value_counts()
            print(f"Templates compatible with all diets: {(self.templates_df['excluded_diets'].apply(len) == 0).sum()}")
            print("\nDiet exclusion frequency:")
            for diet, count in diet_counts.items():
                pct = (count / len(self.templates_df)) * 100
                compatible = len(self.templates_df) - count
                print(f"  {diet:15s}: {compatible:3d} compatible ({100-pct:.1f}%)")
        else:
            print("All templates compatible with all diets")

    def macro_ratio_analysis(self):
        """Analyze macronutrient ratios."""
        print("\n⚖️  MACRONUTRIENT RATIOS")
        print("-" * 60)

        # Calculate ratios (avoid division by zero)
        df = self.templates_df.copy()

        # Calculate percentage of calories from each macro
        df['carbs_calories'] = df['total_carbs_g'] * 4
        df['protein_calories'] = df['total_protein_g'] * 4
        df['fat_calories'] = df['total_fat_g'] * 9

        # Calculate percentages
        total_macro_calories = df['carbs_calories'] + df['protein_calories'] + df['fat_calories']
        df['carbs_pct'] = (df['carbs_calories'] / total_macro_calories * 100).fillna(0)
        df['protein_pct'] = (df['protein_calories'] / total_macro_calories * 100).fillna(0)
        df['fat_pct'] = (df['fat_calories'] / total_macro_calories * 100).fillna(0)

        print(f"Average macro distribution:")
        print(f"  Carbohydrates: {df['carbs_pct'].mean():.1f}%")
        print(f"  Protein:       {df['protein_pct'].mean():.1f}%")
        print(f"  Fat:           {df['fat_pct'].mean():.1f}%")

        # By phase
        print("\nMacro distribution by phase:")
        for phase in df['phase'].unique():
            phase_df = df[df['phase'] == phase]
            print(f"\n  {phase}:")
            print(f"    Carbs:   {phase_df['carbs_pct'].mean():.1f}%")
            print(f"    Protein: {phase_df['protein_pct'].mean():.1f}%")
            print(f"    Fat:     {phase_df['fat_pct'].mean():.1f}%")

        return df

    def food_complexity_analysis(self):
        """Analyze the number of foods per template."""
        print("\n📦 TEMPLATE COMPLEXITY")
        print("-" * 60)

        # Count foods in each template
        food_counts = self.templates_df['foods'].apply(lambda x: len(x) if isinstance(x, list) else 0)

        print(f"Average foods per template: {food_counts.mean():.1f}")
        print(f"Min foods per template: {food_counts.min()}")
        print(f"Max foods per template: {food_counts.max()}")

        print("\nFood count distribution:")
        count_dist = food_counts.value_counts().sort_index()
        for count, freq in count_dist.items():
            pct = (freq / len(self.templates_df)) * 100
            print(f"  {count} foods: {freq:3d} templates ({pct:.1f}%)")

    def generate_visualizations(self):
        """Generate visualization charts."""
        print("\n📈 GENERATING VISUALIZATIONS")
        print("-" * 60)

        # Create output directory
        os.makedirs('analysis_output', exist_ok=True)

        # 1. Macro distribution by phase
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Template Nutrition Analysis', fontsize=16, fontweight='bold')

        # Calories by phase
        self.templates_df.boxplot(column='total_calories', by='phase', ax=axes[0, 0])
        axes[0, 0].set_title('Calorie Distribution by Phase')
        axes[0, 0].set_xlabel('Phase')
        axes[0, 0].set_ylabel('Calories')
        plt.sca(axes[0, 0])
        plt.xticks(rotation=45)

        # Carbs by phase
        self.templates_df.boxplot(column='total_carbs_g', by='phase', ax=axes[0, 1])
        axes[0, 1].set_title('Carbohydrate Distribution by Phase')
        axes[0, 1].set_xlabel('Phase')
        axes[0, 1].set_ylabel('Carbs (g)')
        plt.sca(axes[0, 1])
        plt.xticks(rotation=45)

        # Protein by phase
        self.templates_df.boxplot(column='total_protein_g', by='phase', ax=axes[1, 0])
        axes[1, 0].set_title('Protein Distribution by Phase')
        axes[1, 0].set_xlabel('Phase')
        axes[1, 0].set_ylabel('Protein (g)')
        plt.sca(axes[1, 0])
        plt.xticks(rotation=45)

        # Fat by phase
        self.templates_df.boxplot(column='total_fat_g', by='phase', ax=axes[1, 1])
        axes[1, 1].set_title('Fat Distribution by Phase')
        axes[1, 1].set_xlabel('Phase')
        axes[1, 1].set_ylabel('Fat (g)')
        plt.sca(axes[1, 1])
        plt.xticks(rotation=45)

        plt.tight_layout()
        plt.savefig('analysis_output/macro_by_phase.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: analysis_output/macro_by_phase.png")
        plt.close()

        # 2. Meal type distribution
        fig, ax = plt.subplots(figsize=(10, 6))
        meal_counts = self.templates_df['meal_type'].value_counts()
        meal_counts.plot(kind='bar', ax=ax, color='skyblue', edgecolor='black')
        ax.set_title('Templates by Meal Type', fontsize=14, fontweight='bold')
        ax.set_xlabel('Meal Type')
        ax.set_ylabel('Number of Templates')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.savefig('analysis_output/meal_type_distribution.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: analysis_output/meal_type_distribution.png")
        plt.close()

        # 3. Macro correlation heatmap
        fig, ax = plt.subplots(figsize=(10, 8))
        macro_cols = ['total_carbs_g', 'total_protein_g', 'total_fat_g',
                      'total_calories', 'total_sodium_mg', 'total_fluid_ml']
        correlation = self.templates_df[macro_cols].corr()
        sns.heatmap(correlation, annot=True, fmt='.2f', cmap='coolwarm',
                    center=0, square=True, ax=ax)
        ax.set_title('Nutrient Correlation Matrix', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig('analysis_output/nutrient_correlation.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: analysis_output/nutrient_correlation.png")
        plt.close()

        # 4. Timing window distribution
        fig, ax = plt.subplots(figsize=(12, 6))
        timing_order = self.templates_df.groupby('timing_window')['timing_min_minutes'].mean().sort_values().index
        timing_counts = self.templates_df['timing_window'].value_counts().reindex(timing_order)
        timing_counts.plot(kind='barh', ax=ax, color='lightcoral', edgecolor='black')
        ax.set_title('Templates by Timing Window', fontsize=14, fontweight='bold')
        ax.set_xlabel('Number of Templates')
        ax.set_ylabel('Timing Window')
        plt.tight_layout()
        plt.savefig('analysis_output/timing_distribution.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: analysis_output/timing_distribution.png")
        plt.close()

        print("\n✅ All visualizations generated successfully!")

    def export_summary(self):
        """Export summary data to CSV."""
        print("\n💾 EXPORTING DATA")
        print("-" * 60)

        # Export main statistics
        summary_stats = self.templates_df[[
            'name', 'phase', 'meal_type', 'timing_window',
            'total_calories', 'total_carbs_g', 'total_protein_g', 'total_fat_g',
            'total_sodium_mg', 'total_fluid_ml', 'digestion_speed'
        ]].copy()

        summary_stats.to_csv('analysis_output/template_summary.csv', index=False)
        print("✓ Saved: analysis_output/template_summary.csv")

        # Export detailed template info
        self.templates_df.to_csv('analysis_output/templates_full.csv', index=False)
        print("✓ Saved: analysis_output/templates_full.csv")

    def run_full_analysis(self):
        """Run complete analysis pipeline."""
        try:
            # Fetch data
            self.fetch_templates()

            # Run analyses
            self.basic_statistics()
            self.macro_ratio_analysis()
            self.allergen_analysis()
            self.diet_compatibility_analysis()
            self.food_complexity_analysis()

            # Generate outputs
            self.generate_visualizations()
            self.export_summary()

            print("\n" + "="*60)
            print("✅ ANALYSIS COMPLETE!")
            print("="*60)
            print("\nOutputs saved to ./analysis_output/")
            print("  - PNG charts (4 files)")
            print("  - CSV data files (2 files)")

        except Exception as e:
            print(f"\n❌ Error during analysis: {e}")
            raise


def main():
    """Main entry point."""
    print("🔬 Template Nutrition Profile Analyzer")
    print("=" * 60)

    analyzer = TemplateNutritionAnalyzer()
    analyzer.run_full_analysis()


if __name__ == '__main__':
    main()
