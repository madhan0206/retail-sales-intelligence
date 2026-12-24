"""Reusable Plotly visualization builders with cohesive SaaS BI styling."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.config import CURRENCY_SYMBOL

# Consistent professional SaaS palette
PRIMARY_COLOR = "#1E40AF"      # Deep royal blue
SECONDARY_COLOR = "#0EA5E9"    # Sky blue
ACCENT_COLOR = "#0F766E"       # Teal
WARNING_COLOR = "#D97706"      # Amber
DANGER_COLOR = "#DC2626"       # Crimson
SLATE_COLOR = "#475569"        # Muted slate
GRID_COLOR = "#E2E8F0"         # Subtle light border
PALETTE = [
    "#1E40AF",
    "#0EA5E9",
    "#0F766E",
    "#6366F1",
    "#D97706",
    "#64748B",
    "#2563EB",
    "#14B8A6",
]


def _apply_layout(
    fig: go.Figure,
    title: str,
    xaxis_title: str = "",
    yaxis_title: str = "",
    height: int = 400,
    show_legend: bool = False,
) -> go.Figure:
    """Apply clean, consistent SaaS dashboard styling to any Plotly figure."""
    top_margin = 78 if show_legend else 54
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=15, color="#0F172A"),
            x=0.0,
            xanchor="left",
            y=0.96,
            yanchor="top",
        ),
        height=height,
        margin=dict(l=20, r=20, t=top_margin, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#334155"),
        hovermode="x unified",
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0.0,
        ),
        xaxis=dict(
            title=xaxis_title,
            showgrid=False,
            linecolor=GRID_COLOR,
            tickfont=dict(color="#475569"),
        ),
        yaxis=dict(
            title=yaxis_title,
            gridcolor=GRID_COLOR,
            zerolinecolor=GRID_COLOR,
            tickfont=dict(color="#475569"),
        ),
    )
    return fig


def plot_revenue_trend(
    trend_df: pd.DataFrame,
    title: str = "Revenue Trend",
    show_orders: bool = False,
) -> go.Figure:
    """Line/area chart for sales revenue over time, optionally overlaying orders."""
    fig = go.Figure()
    if trend_df.empty:
        return _apply_layout(fig, title)

    fig.add_trace(
        go.Scatter(
            x=trend_df["Period"],
            y=trend_df["Revenue"],
            mode="lines+markers",
            name=f"Revenue ({CURRENCY_SYMBOL})",
            line=dict(color=PRIMARY_COLOR, width=2.8),
            marker=dict(size=6, color=PRIMARY_COLOR),
            fill="tozeroy",
            fillcolor="rgba(30, 64, 175, 0.08)",
            hovertemplate=f"<b>%{{x}}</b><br>Revenue: {CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
        )
    )

    if show_orders and "Orders" in trend_df.columns:
        fig.add_trace(
            go.Bar(
                x=trend_df["Period"],
                y=trend_df["Orders"],
                name="Orders",
                yaxis="y2",
                marker=dict(color="rgba(14, 165, 233, 0.35)"),
                hovertemplate="Orders: %{y:,}<extra></extra>",
            )
        )
        _apply_layout(fig, title, "Period", f"Revenue ({CURRENCY_SYMBOL})", show_legend=True)
        fig.update_layout(
            yaxis2=dict(
                title="Orders",
                overlaying="y",
                side="right",
                showgrid=False,
                tickfont=dict(color="#0369A1"),
            )
        )
        return fig

    return _apply_layout(fig, title, "Period", f"Revenue ({CURRENCY_SYMBOL})")


def plot_growth_bar(trend_df: pd.DataFrame, title: str = "Revenue Growth (%)") -> go.Figure:
    """Bar chart showing period-over-period percentage growth."""
    df = trend_df.dropna(subset=["GrowthPct"]).copy()
    fig = go.Figure()
    if df.empty:
        return _apply_layout(fig, title)

    colors = [ACCENT_COLOR if val >= 0 else DANGER_COLOR for val in df["GrowthPct"]]
    fig.add_trace(
        go.Bar(
            x=df["Period"],
            y=df["GrowthPct"],
            marker_color=colors,
            hovertemplate="<b>%{x}</b><br>Growth: %{y:+.2f}%<extra></extra>",
        )
    )
    fig = _apply_layout(fig, title, "Period", "Growth (%)")
    fig.update_layout(hovermode="closest")
    return fig


def plot_horizontal_bar(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    xaxis_title: str,
    color: str = PRIMARY_COLOR,
    currency: bool = True,
    height: int = 420,
) -> go.Figure:
    """Clean horizontal bar chart sorted ascending so the largest value sits on top."""
    fig = go.Figure()
    if df.empty:
        return _apply_layout(fig, title, height=height)

    plot_df = df.sort_values(x_col, ascending=True).copy()
    labels = plot_df[y_col].astype(str).apply(lambda s: s[:38] + "…" if len(s) > 39 else s)
    hover = (
        f"<b>%{{y}}</b><br>{xaxis_title}: {CURRENCY_SYMBOL}%{{x:,.2f}}<extra></extra>"
        if currency
        else f"<b>%{{y}}</b><br>{xaxis_title}: %{{x:,.0f}}<extra></extra>"
    )

    fig.add_trace(
        go.Bar(
            x=plot_df[x_col],
            y=labels,
            orientation="h",
            marker_color=color,
            hovertemplate=hover,
        )
    )
    fig = _apply_layout(fig, title, xaxis_title, "", height=height)
    fig.update_layout(hovermode="closest", yaxis=dict(automargin=True))
    return fig


def plot_bar_simple(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    yaxis_title: str,
    color: str = SECONDARY_COLOR,
    currency: bool = True,
    height: int = 360,
) -> go.Figure:
    """Simple vertical bar chart for weekday, hourly, or category breakdowns."""
    fig = go.Figure()
    if df.empty:
        return _apply_layout(fig, title, height=height)

    hover = (
        f"<b>%{{x}}</b><br>{yaxis_title}: {CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>"
        if currency
        else f"<b>%{{x}}</b><br>{yaxis_title}: %{{y:,.0f}}<extra></extra>"
    )
    fig.add_trace(
        go.Bar(
            x=df[x_col],
            y=df[y_col],
            marker_color=color,
            hovertemplate=hover,
        )
    )
    fig = _apply_layout(fig, title, "", yaxis_title, height=height)
    fig.update_layout(hovermode="closest")
    return fig


def plot_donut(
    df: pd.DataFrame,
    names_col: str,
    values_col: str,
    title: str,
    height: int = 380,
) -> go.Figure:
    """Clean donut chart for share breakdowns."""
    if df.empty:
        return _apply_layout(go.Figure(), title, height=height)

    fig = px.pie(
        df,
        names=names_col,
        values=values_col,
        hole=0.52,
        color_discrete_sequence=PALETTE,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate="<b>%{label}</b><br>Value: %{value:,.2f} (%{percent})<extra></extra>",
    )
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#0F172A"), x=0.0),
        height=height,
        margin=dict(l=16, r=16, t=52, b=24),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#334155"),
        legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5),
    )
    return fig


def plot_new_vs_returning(monthly_df: pd.DataFrame, title: str = "New vs Returning Customers") -> go.Figure:
    """Stacked bar chart showing monthly new vs returning identified customers."""
    if monthly_df.empty:
        return _apply_layout(go.Figure(), title)

    fig = px.bar(
        monthly_df,
        x="YearMonth",
        y="Customers",
        color="CustomerStatus",
        barmode="stack",
        color_discrete_map={"New": SECONDARY_COLOR, "Returning": PRIMARY_COLOR},
    )
    fig = _apply_layout(fig, title, "Month", "Customers", show_legend=True)
    fig.update_layout(hovermode="x unified", legend_title_text="")
    return fig


def plot_world_choropleth(
    country_df: pd.DataFrame,
    title: str = "Global Revenue Distribution",
    height: int = 440,
) -> go.Figure:
    """Choropleth map highlighting revenue across countries (maps UCI country names cleanly)."""
    fig = go.Figure()
    if country_df.empty:
        return _apply_layout(fig, title, height=height)

    # Map dataset names that differ from Plotly's built-in country names
    name_map = {
        "EIRE": "Ireland",
        "USA": "United States",
        "RSA": "South Africa",
        "Channel Islands": "United Kingdom",
    }
    map_df = country_df.copy()
    map_df["MapCountry"] = map_df["Country"].replace(name_map)
    map_df = map_df.groupby("MapCountry", as_index=False)["Revenue"].sum()

    fig = px.choropleth(
        map_df,
        locations="MapCountry",
        locationmode="country names",
        color="Revenue",
        color_continuous_scale="Blues",
        labels={"Revenue": f"Revenue ({CURRENCY_SYMBOL})"},
    )
    fig.update_traces(
        hovertemplate=f"<b>%{{location}}</b><br>Revenue: {CURRENCY_SYMBOL}%{{z:,.2f}}<extra></extra>"
    )
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#0F172A"), x=0.0),
        height=height,
        margin=dict(l=0, r=0, t=50, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        geo=dict(
            showframe=False,
            showcoastlines=True,
            coastlinecolor="#CBD5E1",
            projection_type="natural earth",
            bgcolor="rgba(0,0,0,0)",
        ),
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#334155"),
    )
    return fig


def plot_simulation_comparison(
    sim_df: pd.DataFrame,
    title: str = "Original vs Simulated Revenue (Simulation Only)",
) -> go.Figure:
    """Grouped bar chart comparing original historical revenue with simulated revenue."""
    fig = go.Figure()
    if sim_df.empty:
        return _apply_layout(fig, title)

    fig.add_trace(
        go.Bar(
            x=sim_df["Period"],
            y=sim_df["OriginalRevenue"],
            name="Original Revenue",
            marker_color=SLATE_COLOR,
            hovertemplate=f"Original: {CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=sim_df["Period"],
            y=sim_df["SimulatedRevenue"],
            name="Simulated Revenue",
            marker_color=PRIMARY_COLOR,
            hovertemplate=f"Simulated: {CURRENCY_SYMBOL}%{{y:,.2f}}<extra></extra>",
        )
    )
    fig = _apply_layout(fig, title, "Month", f"Revenue ({CURRENCY_SYMBOL})", show_legend=True)
    fig.update_layout(barmode="group")
    return fig
