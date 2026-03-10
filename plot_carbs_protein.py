#!/usr/bin/env python3
"""
Carbs vs Protein Scatterplot by Timing Window

Visualizes the relationship between carbohydrate and protein content
across different timing windows for pre-workout templates.
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure plotting style
sns.set_theme(style="whitegrid")

def create_carbs_protein_plot():
    """Create scatterplot of carbs vs protein colored by timing window."""

    # Initialize Supabase client
    supabase_url = os.getenv('SUPABASE_URL')
    supabase_key = os.getenv('SUPABASE_KEY')
    client: Client = create_client(supabase_url, supabase_key)

    # Fetch templates
    print("Fetching templates from Supabase...")
    response = client.table('templates')\
        .select('name, total_carbs_g, total_protein_g, timing_window, meal_type')\
        .eq('is_active', True)\
        .execute()

    df = pd.DataFrame(response.data)
    print(f"✓ Loaded {len(df)} templates\n")

    # Define color palette for timing windows
    # Order timing windows logically
    timing_order = ['< 30 min', '30-90 min', '1.5-3 hours', '3-4 hours']

    # Filter to only include timing windows that exist in the data
    timing_order = [t for t in timing_order if t in df['timing_window'].unique()]

    # Create color palette
    colors = sns.color_palette("viridis", n_colors=len(timing_order))
    color_map = dict(zip(timing_order, colors))

    # Create figure
    fig, ax = plt.subplots(figsize=(14, 10))

    # Plot each timing window group
    for timing in timing_order:
        subset = df[df['timing_window'] == timing]
        ax.scatter(
            subset['total_carbs_g'],
            subset['total_protein_g'],
            label=timing,
            color=color_map[timing],
            s=120,
            alpha=0.7,
            edgecolors='black',
            linewidth=0.5
        )

    # Customize plot
    ax.set_xlabel('Carbohydrates (g)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Protein (g)', fontsize=14, fontweight='bold')
    ax.set_title('Template Nutrition Profile: Carbs vs Protein by Timing Window',
                 fontsize=16, fontweight='bold', pad=20)

    # Add legend
    ax.legend(title='Timing Window', title_fontsize=12, fontsize=11,
              loc='upper left', framealpha=0.95)

    # Add grid
    ax.grid(True, alpha=0.3, linestyle='--')

    # Add reference lines for median values
    median_carbs = df['total_carbs_g'].median()
    median_protein = df['total_protein_g'].median()
    ax.axvline(median_carbs, color='gray', linestyle=':', alpha=0.5, linewidth=1.5)
    ax.axhline(median_protein, color='gray', linestyle=':', alpha=0.5, linewidth=1.5)

    # Add annotations for medians
    ax.text(median_carbs, ax.get_ylim()[1] * 0.95, f'Median: {median_carbs:.1f}g',
            ha='center', va='top', fontsize=9, color='gray',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))
    ax.text(ax.get_xlim()[1] * 0.95, median_protein, f'Median: {median_protein:.1f}g',
            ha='right', va='center', fontsize=9, color='gray',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))

    # Set reasonable limits
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)

    plt.tight_layout()

    # Save plot
    os.makedirs('analysis_output', exist_ok=True)
    output_path = 'analysis_output/carbs_vs_protein_scatter.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Saved: {output_path}")

    # Print some statistics
    print("\n📊 STATISTICS BY TIMING WINDOW")
    print("=" * 70)

    for timing in timing_order:
        subset = df[df['timing_window'] == timing]
        print(f"\n{timing}:")
        print(f"  Count:          {len(subset)} templates")
        print(f"  Carbs (avg):    {subset['total_carbs_g'].mean():.1f}g (range: {subset['total_carbs_g'].min():.1f}-{subset['total_carbs_g'].max():.1f}g)")
        print(f"  Protein (avg):  {subset['total_protein_g'].mean():.1f}g (range: {subset['total_protein_g'].min():.1f}-{subset['total_protein_g'].max():.1f}g)")
        print(f"  Carb:Protein:   {subset['total_carbs_g'].mean() / max(subset['total_protein_g'].mean(), 0.1):.1f}:1")

    # Show plot (optional - comment out if running headless)
    plt.show()

    print("\n✅ Plot created successfully!")

if __name__ == '__main__':
    print("🎨 Creating Carbs vs Protein Scatterplot")
    print("=" * 70)
    create_carbs_protein_plot()
