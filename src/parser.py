import os
import glob
import pandas as pd
from lxml import etree
import re

NS = {'tei': 'http://www.tei-c.org/ns/1.0'}

KEYWORDS = {
    'NATO': ['nato', 'navo', 'transatlantic', 'collective defence',
             'article 5', 'allied', 'alliance', 'north atlantic'],
    'EU Security': ['european defence', 'strategic autonomy', 'pesco',
                    'eu foreign policy', 'european security'],
    'US Relations': ['united states', 'washington', 'trump', 'biden',
                     'american'],
    'Russia/Ukraine': ['russia', 'ukraine', 'sanctions', 'aggression',
                       'hybrid', 'kremlin', 'moscow', 'putin']
}

PARTIES = [
    'VVD', 'PvdA', 'CDA', 'D66', 'PVV', 'SP',
    'GroenLinks', 'ChristenUnie', 'SGP', 'PvdD',
    'FvD', 'BBB', 'Volt', 'JA21', 'DENK'
]

SENTIMENT_MAP = {
    'pos': 1.0, 'neupos': 0.5, 'mixpos': 0.3,
    'neu': 0.0, 'mix': 0.0,
    'neuneg': -0.5, 'mixneg': -0.3, 'neg': -1.0
}

def get_period(date_str):
    if date_str >= '2022-02-24':
        return 'war'
    elif date_str >= '2020-01-31':
        return 'covid'
    else:
        return 'reference'

def load_speakers(tei_path):
    person_file = os.path.join(tei_path, 'ParlaMint-NL-listPerson.xml')
    tree = etree.parse(person_file)
    root = tree.getroot()
    speakers = {}
    surnames = {}
    for person in root.findall('.//tei:person', NS):
        pid = person.get('{http://www.w3.org/XML/1998/namespace}id')
        name_el = person.find('.//tei:persName', NS)
        if name_el is not None:
            forename = name_el.findtext('tei:forename', '', NS)
            surname = name_el.findtext('tei:surname', '', NS)
            name = f"{forename} {surname}".strip()
        else:
            name = pid
            surname = ''
        party = None
        for aff in person.findall('tei:affiliation', NS):
            ref = aff.get('ref', '')
            if 'party.' in ref and not party:
                party = ref.replace('#party.', '')
        speakers[pid] = {
            'name': name,
            'party': party or 'Unknown',
            'surname': surname
        }
        # Build surname lookup — only surnames longer than 3 chars
        # to avoid common word false matches
        if surname and len(surname) > 3:
            surnames[pid] = surname
    return speakers, surnames

def get_keyword_clusters(text):
    text_lower = text.lower()
    return [c for c, terms in KEYWORDS.items()
            if any(t in text_lower for t in terms)]

def get_cross_references(text, speaker_id, speaker_party, speakers, surnames):
    """Detect mentions of other parties or speakers by surname."""
    refs = []

    # Party mentions
    for party in PARTIES:
        if party == speaker_party:
            continue
        pattern = r'(?<![A-Za-z])' + re.escape(party) + r'(?![A-Za-z])'
        if re.search(pattern, text):
            refs.append(f"party:{party}")

    # Surname mentions
    for pid, surname in surnames.items():
        if pid == speaker_id:
            continue
        pattern = r'(?<![A-Za-z])' + re.escape(surname) + r'(?![A-Za-z])'
        if re.search(pattern, text, re.IGNORECASE):
            refs.append(f"person:{surname}")

    return refs

def parse_file(filepath, speakers, surnames):
    records = []
    try:
        tree = etree.parse(filepath)
        root = tree.getroot()
    except:
        return records

    basename = os.path.basename(filepath)
    parts = basename.replace('ParlaMint-NL-en_', '').split('-')
    try:
        date = f"{parts[0]}-{parts[1]}-{parts[2]}"
        year = int(parts[0])
        chamber = 'tweedekamer' if 'tweedekamer' in basename else 'eerstekamer'
        session_id = basename.replace('.ana.xml', '')
    except:
        return records

    period = get_period(date)
    utterances = root.findall('.//tei:u', NS)

    for u in utterances:
        ana = u.get('ana', '')
        if '#chair' in ana:
            continue

        who = u.get('who', '').replace('#', '')
        words = u.findall('.//tei:w', NS)
        text = ' '.join(w.text for w in words if w.text)

        if not text.strip() or len(text) < 30:
            continue

        measure = u.find('.//tei:measure[@type="sentiment"]', NS)
        if measure is None:
            continue
        sentiment_label = measure.get('ana', '').replace('senti:', '')
        sentiment_score = SENTIMENT_MAP.get(sentiment_label, 0.0)

        speaker_info = speakers.get(who, {
            'name': who, 'party': 'Unknown', 'surname': ''
        })
        speaker_party = speaker_info['party']

        clusters = get_keyword_clusters(text)
        if not clusters:
            continue

        refs = get_cross_references(
            text, who, speaker_party, speakers, surnames
        )

        party_refs = [r.replace('party:', '') for r in refs
                      if r.startswith('party:')]
        person_refs = [r.replace('person:', '') for r in refs
                       if r.startswith('person:')]

        base = {
            'session_id': session_id,
            'date': date,
            'year': year,
            'chamber': chamber,
            'period': period,
            'speaker_id': who,
            'speaker_name': speaker_info['name'],
            'speaker_party': speaker_party,
            'clusters': ', '.join(clusters),
            'sentiment_label': sentiment_label,
            'sentiment_score': sentiment_score,
            'text': text[:500],
            'has_cross_ref': len(refs) > 0,
            'parties_mentioned': ', '.join(party_refs),
            'persons_mentioned': ', '.join(person_refs),
            'has_party_mention': len(party_refs) > 0,
            'has_person_mention': len(person_refs) > 0
        }

        records.append(base)

    return records

def build_dataset(data_root, years=None, max_files=None):
    tei_path = os.path.join(data_root, 'ParlaMint-NL-en.TEI.ana')
    speakers, surnames = load_speakers(tei_path)

    print(f"Loaded {len(speakers)} speakers, {len(surnames)} surnames")

    if years is None:
        years = [2019, 2020, 2021, 2022]

    all_files = []
    for year in years:
        year_path = os.path.join(tei_path, str(year))
        files = glob.glob(os.path.join(year_path, '*.xml'))
        all_files.extend(files)

    if max_files:
        all_files = all_files[:max_files]

    print(f"Parsing {len(all_files)} files...")
    all_records = []
    for i, filepath in enumerate(all_files):
        records = parse_file(filepath, speakers, surnames)
        all_records.extend(records)
        if i % 100 == 0:
            print(f"  {i}/{len(all_files)} files, {len(all_records)} records")

    df = pd.DataFrame(all_records)
    print(f"\nDone. Total records: {len(df)}")
    return df

if __name__ == "__main__":
    DATA_ROOT = r"C:\Users\kiara\Documents\Parliamentary Tool\data"
    OUTPUT = r"C:\Users\kiara\Documents\Parliamentary Tool\data\speeches.parquet"

    df = build_dataset(DATA_ROOT, years=[2019, 2020, 2021, 2022])

    if len(df) > 0:
        df.to_parquet(OUTPUT, index=False)
        print(f"\nSaved to parquet")
        print(f"\nPeriod distribution:\n{df['period'].value_counts()}")
        print(f"\nCross-ref distribution:\n{df['has_cross_ref'].value_counts()}")
        print(f"\nTop party mentions:")
        party_series = (
            df[df['parties_mentioned'] != '']['parties_mentioned']
            .str.split(', ').explode()
            .value_counts().head(10)
        )
        print(party_series)
        print(f"\nTop person mentions:")
        person_series = (
            df[df['persons_mentioned'] != '']['persons_mentioned']
            .str.split(', ').explode()
            .value_counts().head(10)
        )
        print(person_series)
    else:
        print("No records — check keyword matching")