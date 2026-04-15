import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path

# -------------------- PAGE CONFIG --------------------
st.set_page_config(
    page_title="Election Dashboard",
    layout="wide"
)

# -------------------- FILE PATH --------------------
base_path = Path(__file__).parent
file_path = base_path / "Election Analysis.xlsx"

# -------------------- LOAD DATA --------------------
@st.cache_data
def load_data(path):
    df = pd.read_excel(path, engine='openpyxl')
    
    # Clean column names
    df.columns = [str(c).strip() for c in df.columns]

    # Rename variations
    colmap = {}
    for c in df.columns:
        c_low = c.lower()
        if c_low in ['loksabha consti','loksabha constituency']:
            colmap[c] = 'Lokasabha Consti'
        elif c_low in ['vote share','voteshare','vote_share']:
            colmap[c] = 'Vote Share'
        elif c_low in ['candidate','candidates','name']:
            colmap[c] = 'Candidates'

    df = df.rename(columns=colmap)

    # Convert types
    for c in ['Year','Votes','Vote Share']:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')

    df = df.dropna(how='all')
    df = df[df['Year'].notna()]
    df['Year'] = df['Year'].astype(int)

    return df

# Load
df = load_data(file_path)

# -------------------- SIDEBAR FILTERS --------------------
st.sidebar.header("🎛️ Filters")

year = st.sidebar.selectbox("Select Year", sorted(df['Year'].unique(), reverse=True))

district = st.sidebar.multiselect(
    "District",
    sorted(df['District'].dropna().unique())
)

alliance = st.sidebar.multiselect(
    "Alliance",
    sorted(df['Alliance'].dropna().unique())
)

party = st.sidebar.multiselect(
    "Party",
    sorted(df['Party'].dropna().unique())
)

# Apply filters
filtered_df = df[df['Year'] == year]

if district:
    filtered_df = filtered_df[filtered_df['District'].isin(district)]
if alliance:
    filtered_df = filtered_df[filtered_df['Alliance'].isin(alliance)]
if party:
    filtered_df = filtered_df[filtered_df['Party'].isin(party)]

# -------------------- HEADER --------------------
st.title("📊 Election Interactive Dashboard")

# -------------------- KPI CARDS --------------------
col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Votes", int(filtered_df['Votes'].sum()))
col2.metric("Total Candidates", int(filtered_df['Candidates'].count()))
col3.metric("Constituencies", int(filtered_df['Constituency'].nunique()))
col4.metric("Avg Vote Share", round(filtered_df['Vote Share'].mean(), 2))

# -------------------- CHARTS --------------------

# Votes by Alliance
st.subheader("🏳️ Votes by Alliance")
if 'Alliance' in filtered_df.columns:
    alliance_votes = filtered_df.groupby('Alliance')['Votes'].sum().reset_index()
    fig1 = px.bar(alliance_votes, x='Alliance', y='Votes', text_auto=True)
    st.plotly_chart(fig1, use_container_width=True)

# Top Parties
st.subheader("🏆 Top Parties by Votes")
if 'Party' in filtered_df.columns:
    top_party = (
        filtered_df.groupby('Party')['Votes']
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )
    fig2 = px.bar(top_party, x='Votes', y='Party', orientation='h')
    st.plotly_chart(fig2, use_container_width=True)

# -------------------- WINNERS --------------------
st.subheader("🏆 Winners")

ranked = filtered_df.sort_values(
    ['District','Constituency','Votes'],
    ascending=[True, True, False]
)

ranked['rank'] = ranked.groupby(['District','Constituency']).cumcount() + 1
winners = ranked[ranked['rank'] == 1]

st.dataframe(
    winners[['District','Constituency','Candidates','Party','Alliance','Votes']],
    use_container_width=True
)

# -------------------- MARGINS --------------------
st.subheader("🔥 Closest Contests")

second = ranked[ranked['rank'] == 2]

margin = pd.merge(
    winners,
    second,
    on=['District','Constituency'],
    suffixes=('_Winner','_Runner')
)

margin['Vote Margin'] = margin['Votes_Winner'] - margin['Votes_Runner']

closest = margin.sort_values('Vote Margin').head(10)

st.dataframe(
    closest[['District','Constituency','Candidates_Winner','Candidates_Runner','Vote Margin']],
    use_container_width=True
)

# -------------------- FOOTER --------------------
st.markdown("---")
st.caption("Interactive Election Dashboard | Built with Streamlit")