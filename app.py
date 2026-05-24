import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from scipy import stats
import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="PARLA — Parliamentary Alignment across Periods of Geopolitical Shock",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    :root {
        --parla-navy: #1B2A4A;
        --parla-gold: #C4922A;
    }
    .stApp { background-color: #F5F5F5; }
    .main-header {
        background-color: #1B2A4A;
        padding: 1.5rem 2rem;
        margin: -1rem -1rem 2rem -1rem;
        color: white;
    }
    .main-header h1 {
        color: white;
        font-size: 1.8rem;
        margin: 0;
        font-weight: 600;
        letter-spacing: 0.02em;
    }
    .main-header p {
        color: #C4922A;
        margin: 0.3rem 0 0 0;
        font-size: 0.9rem;
    }
    .main-header .tagline {
        color: #8fa3c0;
        font-size: 0.8rem;
        margin-top: 0.2rem;
    }
    .metric-card {
        background: white;
        border-left: 4px solid #C4922A;
        padding: 1rem 1.2rem;
        border-radius: 4px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .metric-card h3 {
        color: #1B2A4A;
        font-size: 1.8rem;
        margin: 0;
        font-weight: 700;
    }
    .metric-card p {
        color: #666;
        font-size: 0.85rem;
        margin: 0.2rem 0 0 0;
    }
    .stTabs [data-baseweb="tab-list"] {
        background-color: #1B2A4A;
        border-radius: 4px;
        padding: 0.3rem;
    }
    .stTabs [data-baseweb="tab"] {
        color: #aaa;
        font-weight: 500;
        font-size: 0.9rem;
    }
    .stTabs [aria-selected="true"] {
        background-color: #C4922A !important;
        color: white !important;
        border-radius: 3px;
    }
    div[data-testid="stSidebarContent"] {
        background-color: #1B2A4A;
        color: white;
    }
    div[data-testid="stSidebarContent"] .stSelectbox label,
    div[data-testid="stSidebarContent"] .stMultiSelect label,
    div[data-testid="stSidebarContent"] p {
        color: white !important;
    }
    .section-title {
        color: #1B2A4A;
        font-size: 1.1rem;
        font-weight: 600;
        margin: 1.5rem 0 0.5rem 0;
        padding-bottom: 0.3rem;
        border-bottom: 2px solid #C4922A;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    path = r"C:\Users\kiara\Documents\HCSS assignment\data\speeches.parquet"
    df = pd.read_parquet(path)
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M').astype(str)
    if 'has_cross_ref' not in df.columns:
        df['has_cross_ref'] = df.get('has_party_mention', False)
    if 'persons_mentioned' not in df.columns:
        df['persons_mentioned'] = ''
    if 'has_person_mention' not in df.columns:
        df['has_person_mention'] = False
    return df

df = load_data()

CRISIS_EVENTS = {
    '2020-01': 'COVID Begins',
    '2021-01': 'Biden Inauguration',
    '2022-02': 'Russia Invades Ukraine',
    '2022-03': 'NATO Emergency Summit',
}

PERIOD_COLORS = {
    'reference': '#4A90D9',
    'covid': '#F5A623',
    'war': '#D0021B'
}

PERIOD_LABELS = {
    'reference': 'Reference (2019–2020)',
    'covid': 'COVID (2020–2022)',
    'war': 'War (2022–)'
}

def add_crisis_lines(fig, y_offset=1.02, step=0.08):
    y_positions = [y_offset + i * step for i in range(len(CRISIS_EVENTS))]
    for i, (month, label) in enumerate(CRISIS_EVENTS.items()):
        fig.add_vline(
            x=month,
            line_dash="dash",
            line_color="#1B2A4A",
            line_width=1.5
        )
        fig.add_annotation(
            x=month,
            y=y_positions[i],
            yref="paper",
            text=label,
            showarrow=False,
            font=dict(size=9, color="#1B2A4A"),
            textangle=0,
            yanchor="bottom",
            xanchor="center",
            bgcolor="rgba(255,255,255,0.8)",
            borderpad=2
        )
    return fig

st.markdown("""
<div class="main-header">
    <h1>PARLA — Parliamentary Alignment across Periods of Geopolitical Shock</h1>
    <p>Tracking cooperation and fragmentation in Dutch transatlantic
    security debate · 2019–2022</p>
    <p class="tagline">ParlaMint-NL v5.0 · Independent Research</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown(
        "<p style='color:#C4922A; font-weight:600; "
        "font-size:1rem;'>Filters</p>",
        unsafe_allow_html=True
    )

    all_clusters = sorted(
        df['clusters'].str.split(', ').explode().unique()
    )
    selected_clusters = st.multiselect(
        "Topic cluster",
        options=all_clusters,
        default=['NATO', 'Russia/Ukraine']
    )

    selected_periods = st.multiselect(
        "Period",
        options=['reference', 'covid', 'war'],
        default=['reference', 'covid', 'war'],
        format_func=lambda x: PERIOD_LABELS[x]
    )

    selected_chamber = st.selectbox(
        "Chamber",
        options=['Both', 'tweedekamer', 'eerstekamer']
    )

    st.markdown("---")
    st.markdown("""
    <p style='color:#8fa3c0; font-size:0.8rem; line-height:1.6;'>
    <b style='color:#C4922A;'>Data</b><br>
    ParlaMint-NL v5.0<br>
    2019–2022<br><br>
    <b style='color:#C4922A;'>Periods</b><br>
    Reference: 2019 – Jan 2020<br>
    COVID: Jan 2020 – Feb 2022<br>
    War: Feb 2022 onwards<br><br>
    <b style='color:#C4922A;'>Method</b><br>
    Utterances are individual speaking
    turns by MPs in parliamentary debate,
    filtered to those containing
    transatlantic security keywords.
    Sentiment is pre-annotated by the
    ParlaMint project using a transformer
    model applied to the Dutch source text.
    Cross-references are detected when
    an MP mentions another party name
    or speaker surname within a security
    utterance.
    </p>
    """, unsafe_allow_html=True)

def filter_df(df, clusters, periods, chamber):
    mask = pd.Series([True] * len(df), index=df.index)
    if clusters:
        mask &= df['clusters'].apply(
            lambda x: any(c in x for c in clusters)
        )
    if periods:
        mask &= df['period'].isin(periods)
    if chamber != 'Both':
        mask &= df['chamber'] == chamber
    return df[mask]

filtered = filter_df(
    df, selected_clusters, selected_periods, selected_chamber
)

tab1, tab2, tab3, tab4 = st.tabs([
    "Overview",
    "Cross-Party Dynamics",
    "Sentiment Trends",
    "AI Briefing"
])

# ── TAB 1: OVERVIEW ──────────────────────────────────────────────────────────
with tab1:
    st.markdown(
        "<p class='section-title'>Transatlantic Security Debate at a Glance</p>",
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""<div class="metric-card">
            <h3>{len(filtered):,}</h3>
            <p>Speaking turns analysed</p>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""<div class="metric-card">
            <h3>{filtered['speaker_id'].nunique()}</h3>
            <p>Unique speakers</p>
        </div>""", unsafe_allow_html=True)
    with col3:
        pct = filtered['has_cross_ref'].mean() * 100
        st.markdown(f"""<div class="metric-card">
            <h3>{pct:.0f}%</h3>
            <p>Speaking turns with cross-party references</p>
        </div>""", unsafe_allow_html=True)
    with col4:
        avg = filtered['sentiment_score'].mean()
        lbl = ("Positive" if avg > 0.1
               else "Negative" if avg < -0.1 else "Neutral")
        st.markdown(f"""<div class="metric-card">
            <h3>{avg:.2f}</h3>
            <p>Avg sentiment score ({lbl})</p>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        "<p class='section-title'>Debate Volume Over Time</p>",
        unsafe_allow_html=True
    )

    monthly = (
        filtered.groupby(['month', 'period'])
        .size().reset_index(name='count')
    )
    monthly['month_dt'] = pd.to_datetime(monthly['month'])
    monthly = monthly.sort_values('month_dt')

    fig = px.bar(
        monthly, x='month', y='count', color='period',
        color_discrete_map=PERIOD_COLORS,
        labels={'count': 'Speaking turns', 'month': '', 'period': 'Period'},
        title='Monthly speaking turns on transatlantic security topics'
    )
    fig = add_crisis_lines(fig)
    fig.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        font_family="Arial",
        height=420,
        margin=dict(t=120, b=40, l=60, r=40),
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.01,
            xanchor='right',
            x=1
        )
    )
    st.plotly_chart(fig, use_container_width=True)

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown(
            "<p class='section-title'>Most Active Speakers</p>",
            unsafe_allow_html=True
        )
        top_speakers = (
            filtered.groupby(['speaker_name', 'speaker_party'])
            .size().reset_index(name='speeches')
            .sort_values('speeches', ascending=False).head(10)
        )
        top_speakers['label'] = (
            top_speakers['speaker_name'] + ' (' +
            top_speakers['speaker_party'] + ')'
        )
        fig2 = px.bar(
            top_speakers, x='speeches', y='label',
            orientation='h',
            color_discrete_sequence=['#1B2A4A'],
            labels={'speeches': 'Speaking turns', 'label': ''}
        )
        fig2.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            height=400,
            margin=dict(t=20, b=40, l=180, r=40),
            yaxis={'categoryorder': 'total ascending'}
        )
        st.plotly_chart(fig2, use_container_width=True)

    with col_b:
        st.markdown(
            "<p class='section-title'>Topic Cluster Distribution</p>",
            unsafe_allow_html=True
        )
        cluster_counts = (
            filtered['clusters'].str.split(', ').explode()
            .value_counts().reset_index()
        )
        cluster_counts.columns = ['cluster', 'count']
        fig3 = px.pie(
            cluster_counts, values='count', names='cluster',
            color_discrete_sequence=[
                '#1B2A4A', '#C4922A', '#4A90D9', '#7B8D8E'
            ]
        )
        fig3.update_traces(textposition='inside', textinfo='percent+label')
        fig3.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            height=400,
            margin=dict(t=20, b=40, l=40, r=40),
            showlegend=False
        )
        st.plotly_chart(fig3, use_container_width=True)

# ── TAB 2: CROSS-PARTY DYNAMICS ───────────────────────────────────────────────
with tab2:
    st.markdown(
        "<p class='section-title'>Cross-Party References: "
        "Cooperation vs Fragmentation</p>",
        unsafe_allow_html=True
    )
    st.markdown("""
    When MPs mention other parties or speakers in transatlantic security
    debates, does the frequency and tone of those references change during
    geopolitical shocks? High reference frequency signals political
    salience; sentiment indicates whether engagement is cooperative
    or adversarial.
    """)

    refs_df = filtered[filtered['has_cross_ref']].copy()

    if len(refs_df) == 0:
        st.warning("No cross-references found with current filters.")
    else:
        col1, col2 = st.columns(2)

        with col1:
            st.markdown(
                "<p class='section-title'>Cross-Reference Rate by Period</p>",
                unsafe_allow_html=True
            )
            ref_rate = (
                filtered.groupby('period')
                .apply(lambda x: x['has_cross_ref'].mean() * 100)
                .reset_index()
            )
            ref_rate.columns = ['period', 'rate']
            ref_rate['period'] = pd.Categorical(
                ref_rate['period'],
                categories=['reference', 'covid', 'war'],
                ordered=True
            )
            ref_rate = ref_rate.sort_values('period')
            ref_rate['label'] = ref_rate['period'].map(PERIOD_LABELS)

            fig4 = px.bar(
                ref_rate, x='label', y='rate', color='period',
                color_discrete_map=PERIOD_COLORS,
                labels={
                    'rate': '% speaking turns with cross-reference',
                    'label': ''
                },
                text='rate',
                category_orders={
                    'label': [
                        PERIOD_LABELS['reference'],
                        PERIOD_LABELS['covid'],
                        PERIOD_LABELS['war']
                    ]
                }
            )
            fig4.update_traces(
                texttemplate='%{text:.1f}%',
                textposition='outside'
            )
            fig4.update_layout(
                plot_bgcolor='white',
                paper_bgcolor='white',
                showlegend=False,
                height=380,
                margin=dict(t=40, b=40, l=60, r=40),
                yaxis=dict(range=[0, 100], title='% of speaking turns')
            )
            st.plotly_chart(fig4, use_container_width=True)

        with col2:
            st.markdown(
                "<p class='section-title'>Sentiment of Cross-References "
                "by Period</p>",
                unsafe_allow_html=True
            )
            period_sent = (
                refs_df.groupby('period')['sentiment_score']
                .agg(['mean', 'std', 'count']).reset_index()
            )
            period_sent.columns = ['period', 'mean', 'std', 'count']
            period_sent['period'] = pd.Categorical(
                period_sent['period'],
                categories=['reference', 'covid', 'war'],
                ordered=True
            )
            period_sent = period_sent.sort_values('period')
            period_sent['label'] = period_sent['period'].map(PERIOD_LABELS)

            fig5 = go.Figure()
            for _, row in period_sent.iterrows():
                fig5.add_trace(go.Bar(
                    x=[row['label']],
                    y=[row['mean']],
                    name=row['period'],
                    marker_color=PERIOD_COLORS.get(row['period'], '#888'),
                    error_y=dict(
                        type='data',
                        array=[row['std']],
                        visible=True
                    ),
                    text=[f"{row['mean']:.3f}"],
                    textposition='outside'
                ))
            fig5.add_hline(
                y=0, line_dash="dash",
                line_color="gray",
                annotation_text="Neutral",
                annotation_position="right"
            )
            fig5.update_layout(
                plot_bgcolor='white',
                paper_bgcolor='white',
                showlegend=False,
                height=380,
                margin=dict(t=40, b=40, l=60, r=40),
                yaxis=dict(
                    range=[-0.5, 0.5],
                    title='Avg Sentiment Score'
                )
            )
            st.plotly_chart(fig5, use_container_width=True)

        st.markdown(
            "<p class='section-title'>Statistical Analysis</p>",
            unsafe_allow_html=True
        )

        col_stat1, col_stat2 = st.columns(2)

        with col_stat1:
            st.markdown("**Effect Size: Cohen's d**")
            st.markdown(
                "How large is the difference in cross-reference "
                "sentiment between periods? Cohen's d measures "
                "practical significance independent of sample size. "
                "Values above 0.2 are small, 0.5 medium, 0.8 large."
            )

            def cohens_d(s1, s2):
                n1, n2 = len(s1), len(s2)
                pooled_std = np.sqrt(
                    ((n1 - 1) * s1.std()**2 + (n2 - 1) * s2.std()**2)
                    / (n1 + n2 - 2)
                )
                return (
                    abs(s1.mean() - s2.mean()) / pooled_std
                    if pooled_std > 0 else 0
                )

            def effect_label(d):
                if d < 0.2:
                    return 'Negligible'
                elif d < 0.5:
                    return 'Small'
                elif d < 0.8:
                    return 'Medium'
                else:
                    return 'Large'

            ref_scores = refs_df[
                refs_df['period'] == 'reference'
            ]['sentiment_score']
            war_scores = refs_df[
                refs_df['period'] == 'war'
            ]['sentiment_score']
            covid_scores = refs_df[
                refs_df['period'] == 'covid'
            ]['sentiment_score']

            cohens_results = []
            for p1, p2, s1, s2 in [
                ('reference', 'covid', ref_scores, covid_scores),
                ('reference', 'war', ref_scores, war_scores),
                ('covid', 'war', covid_scores, war_scores)
            ]:
                if len(s1) > 1 and len(s2) > 1:
                    d = cohens_d(s1, s2)
                    cohens_results.append({
                        'Comparison': (
                            f"{PERIOD_LABELS[p1]} vs "
                            f"{PERIOD_LABELS[p2]}"
                        ),
                        "Cohen's d": f"{d:.3f}",
                        'Effect size': effect_label(d)
                    })

            if cohens_results:
                st.dataframe(
                    pd.DataFrame(cohens_results),
                    use_container_width=True,
                    hide_index=True
                )

        with col_stat2:
            st.markdown("**Trend Analysis: Spearman Correlation**")
            st.markdown(
                "Is cross-reference frequency trending up or down "
                "within each geopolitical period? A positive "
                "correlation means referencing increases over time "
                "within that period."
            )

            monthly_refs = (
                filtered.groupby(['month', 'period'])
                .apply(lambda x: x['has_cross_ref'].mean() * 100)
                .reset_index()
            )
            monthly_refs.columns = ['month', 'period', 'ref_rate']
            monthly_refs['month_num'] = (
                pd.to_datetime(monthly_refs['month'])
                .apply(lambda x: x.timestamp())
            )

            spearman_results = []
            for period in ['reference', 'covid', 'war']:
                period_data = monthly_refs[
                    monthly_refs['period'] == period
                ].sort_values('month_num')

                if len(period_data) > 2:
                    corr, p_val = stats.spearmanr(
                        period_data['month_num'],
                        period_data['ref_rate']
                    )
                    direction = (
                        'Increasing' if corr > 0.1
                        else 'Decreasing' if corr < -0.1
                        else 'Stable'
                    )
                    spearman_results.append({
                        'Period': PERIOD_LABELS[period],
                        'Spearman r': f"{corr:.3f}",
                        'p-value': f"{p_val:.3f}",
                        'Trend': direction
                    })

            if spearman_results:
                st.dataframe(
                    pd.DataFrame(spearman_results),
                    use_container_width=True,
                    hide_index=True
                )

        st.markdown(
            "<p class='section-title'>Most Referenced Parties by Period</p>",
            unsafe_allow_html=True
        )

        party_period_mentions = (
            filtered[filtered['parties_mentioned'] != '']
            .assign(party=filtered['parties_mentioned'].str.split(', '))
            .explode('party')
        )
        party_period_mentions = party_period_mentions[
            party_period_mentions['party'] != ''
        ]

        if len(party_period_mentions) > 0:
            party_period_agg = (
                party_period_mentions.groupby(['period', 'party'])
                .size().reset_index(name='mentions')
            )
            party_period_agg['period'] = pd.Categorical(
                party_period_agg['period'],
                categories=['reference', 'covid', 'war'],
                ordered=True
            )
            party_period_agg = party_period_agg.sort_values(
                ['period', 'mentions'], ascending=[True, False]
            )

            top_parties_per_period = (
                party_period_agg.groupby('period')
                .head(5)
            )
            top_parties_per_period['period_label'] = (
                top_parties_per_period['period'].map(PERIOD_LABELS)
            )

            fig_pp = px.bar(
                top_parties_per_period,
                x='mentions', y='party',
                color='period',
                facet_col='period_label',
                color_discrete_map=PERIOD_COLORS,
                orientation='h',
                labels={
                    'mentions': 'Times mentioned',
                    'party': '',
                    'period_label': ''
                }
            )
            fig_pp.for_each_annotation(
                lambda a: a.update(text=a.text.split('=')[-1])
            )
            fig_pp.update_layout(
                plot_bgcolor='white',
                paper_bgcolor='white',
                height=320,
                showlegend=False,
                margin=dict(t=40, b=40, l=60, r=40)
            )
            fig_pp.update_yaxes(matches=None)
            st.plotly_chart(fig_pp, use_container_width=True)

        st.markdown(
            "<p class='section-title'>Most Referenced Speakers by Period</p>",
            unsafe_allow_html=True
        )

        if (filtered['persons_mentioned'].str.strip().any()
                and filtered['persons_mentioned'].str.len().max() > 0):
            person_period_mentions = (
                filtered[filtered['persons_mentioned'] != '']
                .assign(
                    person=filtered['persons_mentioned'].str.split(', ')
                )
                .explode('person')
            )
            person_period_mentions = person_period_mentions[
                person_period_mentions['person'] != ''
            ]

            if len(person_period_mentions) > 0:
                person_period_agg = (
                    person_period_mentions.groupby(['period', 'person'])
                    .size().reset_index(name='mentions')
                )
                person_period_agg['period'] = pd.Categorical(
                    person_period_agg['period'],
                    categories=['reference', 'covid', 'war'],
                    ordered=True
                )
                person_period_agg = person_period_agg.sort_values(
                    ['period', 'mentions'], ascending=[True, False]
                )

                top_persons_per_period = (
                    person_period_agg.groupby('period')
                    .head(5)
                )
                top_persons_per_period['period_label'] = (
                    top_persons_per_period['period'].map(PERIOD_LABELS)
                )

                fig_sp = px.bar(
                    top_persons_per_period,
                    x='mentions', y='person',
                    color='period',
                    facet_col='period_label',
                    color_discrete_map=PERIOD_COLORS,
                    orientation='h',
                    labels={
                        'mentions': 'Times mentioned',
                        'person': '',
                        'period_label': ''
                    }
                )
                fig_sp.for_each_annotation(
                    lambda a: a.update(text=a.text.split('=')[-1])
                )
                fig_sp.update_layout(
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    height=320,
                    showlegend=False,
                    margin=dict(t=40, b=40, l=80, r=40)
                )
                fig_sp.update_yaxes(matches=None)
                st.plotly_chart(fig_sp, use_container_width=True)
                st.caption(
                    "* 'van Dijk' appears disproportionately due to "
                    "multiple MPs carrying this surname serving in "
                    "parliament during the 2019–2022 period."
                )

# ── TAB 3: SENTIMENT TRENDS ───────────────────────────────────────────────────
with tab3:
    st.markdown(
        "<p class='section-title'>Sentiment Trends Across "
        "Geopolitical Shocks</p>",
        unsafe_allow_html=True
    )

    monthly_sent = (
        filtered.groupby(['month', 'period'])['sentiment_score']
        .mean().reset_index()
    )
    monthly_sent['month_dt'] = pd.to_datetime(monthly_sent['month'])
    monthly_sent = monthly_sent.sort_values('month_dt')

    fig8 = px.line(
        monthly_sent, x='month', y='sentiment_score',
        color='period',
        color_discrete_map=PERIOD_COLORS,
        labels={'sentiment_score': 'Avg Sentiment', 'month': ''},
        title='Monthly average sentiment on transatlantic security topics',
        markers=True
    )
    fig8 = add_crisis_lines(fig8)
    fig8.add_hline(y=0, line_dash="dot", line_color="gray")
    fig8.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=460,
        margin=dict(t=140, b=40, l=60, r=40),
        font_family="Arial",
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.01,
            xanchor='right',
            x=1
        )
    )
    st.plotly_chart(fig8, use_container_width=True)

    st.markdown(
        "<p class='section-title'>Sentiment by Topic Cluster "
        "and Period</p>",
        unsafe_allow_html=True
    )

    cluster_rows = []
    for _, row in filtered.iterrows():
        for cluster in row['clusters'].split(', '):
            cluster_rows.append({
                'cluster': cluster,
                'period': row['period'],
                'sentiment_score': row['sentiment_score']
            })

    cp_df = pd.DataFrame(cluster_rows)
    cp_agg = (
        cp_df.groupby(['cluster', 'period'])['sentiment_score']
        .mean().reset_index()
    )
    cp_agg['period'] = pd.Categorical(
        cp_agg['period'],
        categories=['reference', 'covid', 'war'],
        ordered=True
    )
    cp_agg = cp_agg.sort_values(['cluster', 'period'])
    cp_agg['period_label'] = cp_agg['period'].map(PERIOD_LABELS)

    fig9 = px.bar(
        cp_agg, x='cluster', y='sentiment_score',
        color='period', barmode='group',
        color_discrete_map=PERIOD_COLORS,
        category_orders={'period': ['reference', 'covid', 'war']},
        labels={
            'sentiment_score': 'Avg Sentiment',
            'cluster': 'Topic Cluster',
            'period': 'Period'
        },
        title='Sentiment by topic cluster across periods'
    )
    fig9.add_hline(y=0, line_dash="dot", line_color="gray")
    fig9.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(t=40, b=40, l=60, r=40),
        font_family="Arial",
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.01,
            xanchor='right',
            x=1
        )
    )
    st.plotly_chart(fig9, use_container_width=True)

# ── TAB 4: AI BRIEFING ────────────────────────────────────────────────────────
with tab4:
    st.markdown(
        "<p class='section-title'>AI Briefing Generator</p>",
        unsafe_allow_html=True
    )
    st.markdown(
        "Generate a structured intelligence briefing on parliamentary "
        "discourse for any speaker or period using Claude. "
        "Briefings are generated from a sample of matching speaking "
        "turns and are intended as analytical starting points."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        briefing_period = st.selectbox(
            "Select period",
            options=['reference', 'covid', 'war'],
            format_func=lambda x: PERIOD_LABELS[x]
        )
    with col2:
        speakers_list = sorted(
            filtered['speaker_name'].dropna().unique()
        )
        briefing_speaker = st.selectbox(
            "Select speaker (optional)",
            options=['All speakers'] + speakers_list
        )
    with col3:
        briefing_cluster = st.selectbox(
            "Topic cluster",
            options=[
                'All', 'NATO', 'Russia/Ukraine',
                'US Relations', 'EU Security'
            ]
        )

    if st.button("Generate Briefing", type="primary"):
        brief_df = filtered[
            filtered['period'] == briefing_period
        ].copy()

        if briefing_speaker != 'All speakers':
            brief_df = brief_df[
                brief_df['speaker_name'] == briefing_speaker
            ]
        if briefing_cluster != 'All':
            brief_df = brief_df[
                brief_df['clusters'].str.contains(briefing_cluster)
            ]

        if len(brief_df) == 0:
            st.warning("No speeches found for the selected filters.")
        else:
            sample = brief_df.sample(
                min(15, len(brief_df)), random_state=42
            )
            speeches_text = "\n\n".join([
                f"[{row['date'].strftime('%Y-%m-%d')} | "
                f"{row['speaker_name']} ({row['speaker_party']}) | "
                f"Sentiment: {row['sentiment_label']}]\n{row['text']}"
                for _, row in sample.iterrows()
            ])

            period_label = PERIOD_LABELS[briefing_period]
            speaker_label = (
                briefing_speaker
                if briefing_speaker != 'All speakers'
                else 'all speakers'
            )

            prompt = f"""You are an independent security analyst. Based on the following Dutch parliamentary
speeches from the {period_label} period, generate a concise intelligence
briefing on the discourse of {speaker_label} regarding transatlantic
security topics ({briefing_cluster}).

Format the briefing as:
## Key Positions
## Dominant Tone
## Notable Shifts or Patterns
## Policy Relevance

Speeches:
{speeches_text}

Keep the briefing factual, neutral, and under 400 words."""

            with st.spinner("Generating briefing..."):
                try:
                    client = anthropic.Anthropic(
                        api_key=os.getenv("ANTHROPIC_API_KEY")
                    )
                    message = client.messages.create(
                        model="claude-sonnet-4-5",
                        max_tokens=1000,
                        messages=[{
                            "role": "user",
                            "content": prompt
                        }]
                    )
                    briefing_text = message.content[0].text

                    st.markdown("---")
                    st.markdown(
                        f"**Briefing: {speaker_label.title()} | "
                        f"{period_label} | {briefing_cluster}**"
                    )
                    st.markdown(briefing_text)

                    st.download_button(
                        label="Download briefing",
                        data=briefing_text,
                        file_name=(
                            f"parla_briefing_{briefing_period}_"
                            f"{briefing_speaker.replace(' ', '_')}.txt"
                        ),
                        mime="text/plain"
                    )
                except Exception as e:
                    st.error(f"API error: {e}")