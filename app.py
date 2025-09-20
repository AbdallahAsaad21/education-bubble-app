import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Education Bubble Chart", layout="wide")
st.title("Public vs Private Schools — Bubble Sized by Universities")

# ==== Load Data ====
CSV_PATH = "merged_data.csv"
DISTRICT = "District_x"

@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    return df

df = load_data(CSV_PATH)

# ==== Column references ====
COL_PUBLIC_SCHOOLS  = "Type and size of educational resources - public schools"
COL_PRIVATE_SCHOOLS = "Type and size of educational resources - private schools"
COL_UNIV_LU         = "Nb of universities by type - Lebanese University branches"
COL_UNIV_PRIV       = "Nb of universities by type - Private universities"
COL_ILLITERACY      = "PercentageofEducationlevelofresidents-illeterate"
COL_DROPOUT         = "PercentageofSchooldropout"

# Ensure numeric
for c in [COL_PUBLIC_SCHOOLS, COL_PRIVATE_SCHOOLS, COL_UNIV_LU, COL_UNIV_PRIV, COL_ILLITERACY, COL_DROPOUT]:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")

# Compute total universities
df["Total_Universities"] = df[[COL_UNIV_LU, COL_UNIV_PRIV]].fillna(0).sum(axis=1)

# ==== Sidebar (dropdown-style inside an expander) ====
with st.sidebar.expander("Options", expanded=True):
    size_choice = st.selectbox(
        "Bubble size by",
        ["Total universities", "Lebanese universities (LU)", "Private universities"],
        index=0
    )
    color_choice = st.selectbox(
        "Color by (district mean)",
        ["Illiteracy %", "Dropout %"],
        index=0
    )
    size_max = st.slider("Bubble size scale", min_value=20, max_value=120, value=60, step=5)
    
    min_univ = st.slider("Min universities (hide tiny bubbles)", min_value=0, max_value=13, value=0, step=1)

    st.markdown("---")
    # controls for the second chart
    bar_mode = st.selectbox("Second chart: bar layout", ["Grouped", "Stacked"], index=0)
    top_n = st.slider("Top N districts (second chart)", min_value=3, max_value=15, value=8, step=1)

# Map controls to columns
if size_choice == "Total universities":
    size_col = "Total_Universities"
elif size_choice == "Lebanese universities (LU)":
    size_col = COL_UNIV_LU
else:
    size_col = COL_UNIV_PRIV

color_col = COL_ILLITERACY if color_choice == "Illiteracy %" else COL_DROPOUT

# ==== Aggregate to district level (for both charts) ====
agg_dict = {
    COL_PUBLIC_SCHOOLS: "sum",
    COL_PRIVATE_SCHOOLS: "sum",
    size_col: "sum",
}
if color_col in df.columns:
    agg_dict[color_col] = "mean"

agg = (
    df.groupby(DISTRICT, as_index=False)
      .agg(agg_dict)
      .rename(columns={
          COL_PUBLIC_SCHOOLS: "PublicSchools",
          COL_PRIVATE_SCHOOLS: "PrivateSchools",
          size_col: "BubbleSize",
          color_col: "ColorMetric"
      })
)

# Clean / filter
agg = agg.dropna(subset=["PublicSchools", "PrivateSchools", "BubbleSize"])
agg = agg[(agg["PublicSchools"] >= 0) & (agg["PrivateSchools"] >= 0)]
agg = agg[agg["BubbleSize"] >= min_univ]

# ===================== Chart 1: Bubble =====================
fig1 = px.scatter(
    agg,
    x="PublicSchools", y="PrivateSchools",
    size="BubbleSize",
    color="ColorMetric",
    hover_name=DISTRICT,
    text="BubbleSize", 
    labels={
        "PublicSchools": "Public schools",
        "PrivateSchools": "Private schools",
        "BubbleSize": size_choice,
        "ColorMetric": f"{color_choice} (mean)"
    },
    title=f"Public vs Private Schools — Bubbles = {size_choice}, Color = {color_choice} (district mean)",
    size_max=size_max
)
fig1.update_traces(textposition="middle center", textfont=dict(size=12, color="white"))
fig1.update_layout(height=700, margin=dict(l=60, r=40, t=80, b=60), legend_title=color_choice)
st.plotly_chart(fig1, use_container_width=True)

# ===================== Chart 2: Top N Districts — Public vs Private Schools =====================
# Pick top N by the same university metric used for bubble size
top_df = agg.sort_values("BubbleSize", ascending=False).head(top_n)

# reshape for grouped/stacked bar
bars = (
    top_df[[DISTRICT, "PublicSchools", "PrivateSchools"]]
    .melt(id_vars=[DISTRICT], var_name="SchoolType", value_name="Count")
)

bar_title = f"Top {len(top_df)} Districts by {size_choice} — Public vs Private Schools"
fig2 = px.bar(
    bars,
    x=DISTRICT, y="Count", color="SchoolType",
    barmode="group" if bar_mode == "Grouped" else "stack",
    labels={"Count": "Number of schools", DISTRICT: "District", "SchoolType": "Type"},
    title=bar_title
)
fig2.update_layout(height=500, margin=dict(l=60, r=40, t=70, b=80), xaxis_tickangle=-30)
st.plotly_chart(fig2, use_container_width=True)

# ==== Insights box ====
with st.expander("Notes & Insights"):
    st.write(f"""
    - **Bubble chart:** X = Public schools, Y = Private schools. Bubble size & label = **{size_choice}** (district sum). Color = average **{color_choice}**.
    - **Bar chart:** Shows **Public vs Private schools** for the **top {len(top_df)} districts** ranked by **{size_choice}**.
    - Use **Min universities** to filter out districts with few universities and focus analysis.
    """)