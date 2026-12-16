import json
from agent_data_processor import DataProcessorAgent

config = json.load(open('config.json'))
dp = DataProcessorAgent(config)
raw = json.load(open('test_raw_data.json'))

rows = raw['actions'][0]['returnValue']['factMap']['T!T']['rows']
print(f'Current report has {len(rows)} cases:')
for row in rows:
    cells = row['dataCells']
    print(f"- {cells[0]['label']}: {cells[5]['label']}")

print(f'\nProcessed: {len(dp.process(raw))} China-related cases')
