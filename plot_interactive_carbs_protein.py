#!/usr/bin/env python3
"""
Interactive Carbs vs Protein Scatterplot

Creates an interactive plot where you can hover over points to see
template names and detailed nutrition information.
"""

import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def create_interactive_plot():
    """Create interactive scatterplot with hover details."""

    # Initialize Supabase client
    supabase_url = os.getenv('SUPABASE_URL')
    supabase_key = os.getenv('SUPABASE_KEY')
    client: Client = create_client(supabase_url, supabase_key)

    # Fetch templates
    print("Fetching templates from Supabase...")
    response = client.table('templates')\
        .select('name, total_carbs_g, total_protein_g, total_fat_g, '
                'total_calories, timing_window, meal_type, digestion_speed')\
        .eq('is_active', True)\
        .execute()

    df = pd.DataFrame(response.data)
    print(f"✓ Loaded {len(df)} templates\n")

    # Calculate carb:protein ratio
    df['carb_protein_ratio'] = (df['total_carbs_g'] / df['total_protein_g'].replace(0, 0.1)).round(1)

    # Order timing windows logically for color assignment
    timing_order = ['< 30 min', '30-90 min', '1.5-3 hours', '3-4 hours']
    df['timing_window'] = pd.Categorical(df['timing_window'],
                                         categories=timing_order,
                                         ordered=True)
    df = df.sort_values('timing_window')

    # Create hover text with all relevant info
    df['hover_text'] = df.apply(lambda row:
        f"<b>{row['name']}</b><br>" +
        f"Timing: {row['timing_window']}<br>" +
        f"Meal Type: {row['meal_type']}<br>" +
        f"<br><b>Macros:</b><br>" +
        f"Carbs: {row['total_carbs_g']:.1f}g<br>" +
        f"Protein: {row['total_protein_g']:.1f}g<br>" +
        f"Fat: {row['total_fat_g']:.1f}g<br>" +
        f"Calories: {row['total_calories']:.0f}<br>" +
        f"<br>Carb:Protein: {row['carb_protein_ratio']:.1f}:1<br>" +
        f"Digestion: {row['digestion_speed']}",
        axis=1
    )

    # Create distinct color palette for timing windows
    distinct_colors = {
        '< 30 min': '#FF6B6B',      # Red
        '30-90 min': '#FFA07A',     # Light salmon
        '1.5-3 hours': '#95E1D3',   # Mint green
        '3-4 hours': '#2D5016'      # Dark green
    }

    # Create the plot using plotly express
    fig = px.scatter(
        df,
        x='total_carbs_g',
        y='total_protein_g',
        color='timing_window',
        color_discrete_map=distinct_colors,
        hover_data={'hover_text': True,
                    'total_carbs_g': False,
                    'total_protein_g': False,
                    'timing_window': False},
        title='Template Nutrition Profile: Carbs vs Protein by Timing Window',
        labels={
            'total_carbs_g': 'Carbohydrates (g)',
            'total_protein_g': 'Protein (g)',
            'timing_window': 'Timing Window'
        },
        size_max=15
    )

    # Update traces to use custom hover template
    fig.update_traces(
        marker=dict(size=12, line=dict(width=1, color='black')),
        hovertemplate='%{customdata[0]}<extra></extra>'
    )

    # Update layout
    fig.update_layout(
        width=1200,
        height=800,
        font=dict(size=12),
        title=dict(font=dict(size=18, family='Arial Black')),
        xaxis=dict(
            title=dict(font=dict(size=14, family='Arial Black')),
            gridcolor='lightgray',
            gridwidth=0.5,
            range=[0, df['total_carbs_g'].max() * 1.05]
        ),
        yaxis=dict(
            title=dict(font=dict(size=14, family='Arial Black')),
            gridcolor='lightgray',
            gridwidth=0.5,
            range=[0, df['total_protein_g'].max() * 1.05]
        ),
        hovermode='closest',
        plot_bgcolor='white',
        legend=dict(
            title=dict(text='Timing Window', font=dict(size=13)),
            font=dict(size=11),
            bgcolor='rgba(255,255,255,0.9)',
            bordercolor='black',
            borderwidth=1
        )
    )

    # Add median reference lines
    median_carbs = df['total_carbs_g'].median()
    median_protein = df['total_protein_g'].median()

    fig.add_hline(
        y=median_protein,
        line_dash="dot",
        line_color="gray",
        opacity=0.5,
        annotation_text=f"Median Protein: {median_protein:.1f}g",
        annotation_position="right"
    )

    fig.add_vline(
        x=median_carbs,
        line_dash="dot",
        line_color="gray",
        opacity=0.5,
        annotation_text=f"Median Carbs: {median_carbs:.1f}g",
        annotation_position="top"
    )

    # Save as interactive HTML
    os.makedirs('analysis_output', exist_ok=True)
    output_html = 'analysis_output/carbs_vs_protein_interactive.html'
    fig.write_html(output_html)
    print(f"✓ Saved interactive plot: {output_html}")

    # Also save as static image
    output_png = 'analysis_output/carbs_vs_protein_interactive.png'
    fig.write_image(output_png, width=1200, height=800)
    print(f"✓ Saved static image: {output_png}")

    # Print statistics
    print("\n📊 TEMPLATE STATISTICS")
    print("=" * 70)
    print(f"Total templates: {len(df)}")
    print(f"\nCarbohydrates:")
    print(f"  Range: {df['total_carbs_g'].min():.1f}g - {df['total_carbs_g'].max():.1f}g")
    print(f"  Mean:  {df['total_carbs_g'].mean():.1f}g")
    print(f"  Median: {median_carbs:.1f}g")
    print(f"\nProtein:")
    print(f"  Range: {df['total_protein_g'].min():.1f}g - {df['total_protein_g'].max():.1f}g")
    print(f"  Mean:  {df['total_protein_g'].mean():.1f}g")
    print(f"  Median: {median_protein:.1f}g")

    # Show in browser
    print(f"\n🌐 Opening interactive plot in browser...")
    fig.show()

    print("\n✅ Interactive plot created successfully!")
    print(f"\n💡 TIP: Open {output_html} in your browser to explore the data.")
    print("     Hover over any point to see template details!")


if __name__ == '__main__':
    print("🎨 Creating Interactive Carbs vs Protein Scatterplot")
    print("=" * 70)
    create_interactive_plot()
