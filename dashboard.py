import json
from pathlib import Path

import streamlit as st

st.set_page_config(page_title='PatchLab', layout='wide')
st.title('PatchLab repair trials')
campaign = st.selectbox('Experiment', ['Sprint', 'Typed test follow-up', 'Historical audit', 'Local runs'])
directories = {'Sprint':'experiments/sprint/trials', 'Typed test follow-up':'experiments/sprint/typed-tests',
               'Historical audit':'experiments/audit/trials', 'Local runs':'runs'}
directory = Path(directories[campaign])
files = sorted(directory.rglob('*.json') if campaign=='Local runs' else directory.glob('*.json'))
records = {}
for path in files:
    data = json.loads(path.read_text(encoding='utf8'))
    if isinstance(data, dict) and {'mode', 'task', 'attempts', 'verdict', 'calls'} <= data.keys():
        records[path] = data
if not records:
    st.info('Run python -m patchlab to record a trial.')
    st.stop()

st.dataframe([dict(mode=r['mode'], task=r['task'], seed=r['seed'], model=r['model'], verdict=r['verdict'],
                   attempts=len(r['attempts']), seconds=r['seconds'],
                   input_tokens=sum(c['input_tokens'] for c in r['calls']),
                   output_tokens=sum(c['output_tokens'] for c in r['calls']))
              for r in records.values()], hide_index=True)
path = st.selectbox('Trial', list(records))
record = records[path]
for i, attempt in enumerate(record['attempts'], 1):
    st.subheader(f'Attempt {i}')
    st.code(attempt.get('diff', attempt.get('validation_error', attempt.get('error', ''))), language='diff')
    st.write(attempt.get('explanation', ''))
    for group in ('development','generated_results'):
        if attempt.get(group):
            st.caption(group.replace('_',' ').capitalize())
            st.dataframe([dict(args=json.dumps(row['args']), expected=json.dumps(row['expected']),
                               actual=json.dumps(row['actual']), passed=row['passed'])
                          for row in attempt[group]], hide_index=True)
with st.expander('Complete trial record'):
    st.json(record)






