import json

data = json.load(open('test_raw_data.json'))
rows = data['actions'][0]['returnValue']['factMap']['T!T']['rows']
print(f'Total cases: {len(rows)}')
for i, row in enumerate(rows):
    cells = row['dataCells']
    print(f"Case {i+1}: {cells[0]['label']} - {cells[5]['label']}")
