# PARLA — Parliamentary Alignment across Periods of Geopolitical Shock

**Independent Research Project · May 2026**

A Streamlit-based intelligence tool for analysing how Dutch parliamentary discourse on transatlantic security shifts across geopolitical shocks, and whether those shocks drive cross-party cooperation or fragmentation.

Cooperation is operationalised as high cross-party reference frequency combined with positive or neutral sentiment. Fragmentation is indicated by declining reference rates or adversarial tone in cross-party mentions.

---

## Research Question

Do geopolitical shocks drive cross-party cooperation or fragmentation in Dutch parliamentary debate on transatlantic security?

Cross-party references — when MPs mention other parties or speakers by name in transatlantic security debates — are used as the primary indicator of political engagement. The sentiment of those references indicates whether engagement is cooperative (positive/neutral) or adversarial (negative).

---

## Tool Overview

The tool analyses 8,750 speaking turns from the ParlaMint-NL corpus (2019–2022) filtered to transatlantic security topics across four keyword clusters: NATO, Russia/Ukraine, US Relations, and EU Security.

Three geopolitical periods are compared:

| Period | Dates | Description |
|---|---|---|
| Reference | 2019 – Jan 2020 | Baseline parliamentary activity |
| COVID | Jan 2020 – Feb 2022 | Pandemic period |
| War | Feb 2022 onwards | Russia's invasion of Ukraine |

These period boundaries are pre-defined by the ParlaMint dataset itself, not by the author.

---

## Analytical Tabs

### Overview
Summary metrics, monthly debate volume over time with crisis event annotations, most active speakers, and topic cluster distribution.

### Cross-Party Dynamics
Core analytical output. Includes:
- Cross-reference rate by period
- Sentiment of cross-references by period
- Cohen's d effect size comparing sentiment across periods
- Spearman correlation tracking cross-reference frequency trends within each period
- Most referenced parties broken down by period
- Most referenced speakers broken down by period

### Sentiment Trends
Monthly average sentiment on transatlantic security topics across periods, with crisis events marked. Sentiment breakdown by topic cluster and period.

### AI Briefing
Claude-powered intelligence briefing generator. Select a period, speaker, and topic cluster to generate a structured intelligence briefing from matching parliamentary speeches. Output downloadable as a text file.

---

## Data

| Field | Detail |
|---|---|
| Source | ParlaMint-NL-en v5.0 |
| Provider | CLARIN research infrastructure |
| Coverage | Dutch parliamentary debates (Tweede Kamer and Eerste Kamer), 2019–2022 |
| Raw size | 2.65GB XML, 2,409 session files |
| Records | 8,750 speaking turns on transatlantic security topics |

The corpus is linguistically annotated with pre-computed utterance-level sentiment scores using a transformer model applied to the Dutch source text by Nikola Ljubešić, University of Zagreb. The English version used here is machine-translated.

**Sentiment is not computed by this tool** — it is taken directly from the ParlaMint annotation layer.

---

## Methodology

### Data Processing

- XML parsing via `lxml` across 2,409 session files
- Chair utterances filtered out (procedural, non-political)
- Speaking turns under 30 characters excluded
- Speaker metadata harmonized from `ParlaMint-NL-listPerson.xml`
- Sentiment labels mapped to numerical scores (−1.0 to +1.0)
- Period labels derived from date using ParlaMint's pre-defined boundaries
- Keyword cluster detection via term matching across four transatlantic security domains
- Cross-reference detection via regex word boundary matching on party names and speaker surnames
- Output saved to Parquet for fast loading

### Sentiment Mapping

| Label | Score | Meaning |
|---|---|---|
| pos | +1.0 | Clearly positive |
| neupos | +0.5 | Leaning positive |
| mixpos | +0.3 | Mixed, positive lean |
| neu | 0.0 | Neutral |
| mix | 0.0 | Genuinely mixed |
| mixneg | −0.3 | Mixed, negative lean |
| neuneg | −0.5 | Leaning negative |
| neg | −1.0 | Clearly negative |

### Keyword Clusters

| Cluster | Terms |
|---|---|
| NATO | nato, navo, transatlantic, collective defence, article 5, allied, alliance, north atlantic |
| EU Security | european defence, strategic autonomy, pesco, eu foreign policy, european security |
| US Relations | united states, washington, trump, biden, american |
| Russia/Ukraine | russia, ukraine, sanctions, aggression, hybrid, kremlin, moscow, putin |

### Statistical Analysis

Two complementary methods are used:

**Cohen's d** measures the practical effect size of sentiment differences between periods, independent of sample size. Values below 0.2 are negligible, 0.2–0.5 small, 0.5–0.8 medium, above 0.8 large.

**Spearman rank correlation** tests whether cross-reference frequency trends upward or downward within each geopolitical period. A positive correlation indicates increasing cross-party engagement as the period progresses; negative indicates declining engagement.

### Proposed SQL Schema (not implemented)

```sql
CREATE TABLE utterances (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(100),
    date DATE,
    period VARCHAR(20),
    speaker_id VARCHAR(100),
    sentiment_score FLOAT,
    sentiment_label VARCHAR(20),
    clusters TEXT,
    parties_mentioned TEXT,
    persons_mentioned TEXT,
    has_cross_ref BOOLEAN,
    chamber VARCHAR(20),
    text TEXT
);

CREATE TABLE speakers (
    speaker_id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(200),
    party VARCHAR(50),
    chamber VARCHAR(20)
);

CREATE TABLE sessions (
    session_id VARCHAR(100) PRIMARY KEY,
    date DATE,
    period VARCHAR(20),
    chamber VARCHAR(20),
    year INT
);
```

---

## Key Findings

1. **Cross-party reference rate declines during the war period** — MPs reference other parties slightly less during the Ukraine invasion period (59.8%) compared to COVID (66.7%) and the reference period (63.0%), suggesting a degree of inward focus during acute crisis.

2. **Sentiment of cross-party references is stable across periods** — Average sentiment scores (reference: 0.106, covid: 0.097, war: 0.098) show negligible effect sizes (Cohen's d < 0.2 for all comparisons). Dutch parliamentary cross-party engagement maintains a consistently mildly positive tone regardless of geopolitical context.

3. **NATO dominates the transatlantic security discourse** at 49.7% of topic cluster mentions, followed by Russia/Ukraine at 41.7% — reflecting the dataset's concentration around the 2022 invasion.

4. **Mark Rutte is the most active speaker** on transatlantic security topics by a significant margin, consistent with his role as Prime Minister throughout the dataset period and his subsequent appointment as NATO Secretary General.

5. **VVD is the most referenced party** in transatlantic security debates across all three periods, reflecting its dominant position in Dutch government throughout the period.

---

## Limitations

- **Machine translation**: Sentiment was computed on Dutch source text but speeches are presented in English translation. Translation artifacts may affect readability.
- **Keyword matching**: Cross-references are detected via term matching, which may include false positives for ambiguous terms.
- **Sentiment granularity**: Pre-computed sentiment captures utterance-level tone but cannot distinguish the target of sentiment within an utterance.
- **Period imbalance**: The war period covers only a few months (February–mid-2022), making direct comparison with longer periods less reliable.
- **Surname ambiguity**: Common Dutch surnames (e.g. van Dijk) may be over-represented in speaker mentions due to multiple MPs sharing the same surname.
- **Reflection problem**: Cross-reference frequency cannot distinguish genuine cooperation from reactive criticism — both produce high reference rates.

---

## Technology Stack

| Component | Technology |
|---|---|
| UI framework | Streamlit |
| Data processing | pandas, lxml |
| Statistical analysis | scipy |
| Visualisation | plotly |
| AI component | Anthropic Claude API (claude-sonnet-4-5) |
| Data format | Parquet (pyarrow) |
| Environment | Python 3.10, Anaconda |

---

## Setup

### Requirements

```bash
pip install streamlit pandas lxml plotly scipy anthropic python-dotenv pyarrow
```

### Environment

Create a `.env` file in the project root:
ANTHROPIC_API_KEY=your-key-here

### Data

Download `ParlaMint-NL-en.ana.tgz` from:
http://hdl.handle.net/11356/1486

Extract to the `data/` folder. Then run the parser:

```bash
python src/parser.py
```

### Run

```bash
streamlit run app.py
```

---

## Project Structure
parliamentary-tool/
├── app.py                          # Streamlit application
├── src/
│   └── parser.py                   # XML parser and data pipeline
├── data/
│   ├── ParlaMint-NL-en.TEI.ana/    # Raw XML (not pushed to GitHub)
│   └── speeches.parquet            # Processed dataset (not pushed)
├── .env                            # API key (not pushed)
├── .gitignore
├── requirements.txt
└── README.md

---

## Author

Kiara Borisova
MSc Data Science and Society, Tilburg University
Independent Research Project · May 2026