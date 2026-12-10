import json, requests, re
from bs4 import BeautifulSoup


# Needs more comtemplation since the only way to get synthesized tag for id fusions is to take it from the skyshards directed wiki page sooooo just take the output recipe list then cause we have to link it to them regardless


res = requests.get(f"https://hypixelskyblock.minecraft.wiki/w/Attributes/List")
soup = BeautifulSoup(res.content, 'html.parser')
    
raw_data = []
rarities = ['Common', 'Uncommon', 'Rare', 'Epic', 'Legendary']

tables = soup.find_all('table', class_='wikitable')
for table in tables:
    raw_data.extend(table.find_all('tr'))


# with open('test_out.txt', 'w', encoding='utf-8') as f:
#     f.write(str(raw_data))

new_out = []
for tr in raw_data:
    row = []
    for td in tr.find_all('td'):
        ul = td.find('ul')
        if ul:
            row.append([" ".join(li.get_text(separator=" ", strip=True).split()) for li in ul])
        else:
            row.append(td.get_text(strip=True))
    new_out.append(row)
data = new_out

data = [i for i in data if i]

name_to_id = {shard[2].replace(' Shard', ''): shard[1] for shard in data}
group_name_set = set([i.lower() for i in rarities])
for shard in data:
    for i in shard[6].split(', '):
        if i:
            group_name_set.add(i.lower())
    group_name_set.add(shard[7].lower())
    group_name_set.add(shard[8].lower())

# print()
# print(group_name_set)
# print()
# print(name_to_id)
# print()

# with open('output.txt', 'w', encoding='utf-8') as f:
#     f.write(json.dumps(data, indent=4))


# def flattenAsList(x):
#     return [j for i in x for j in (i if isinstance(i, (list, tuple)) else (i,))]


def getSpecialFusionRecipes(fusion_lines):
    out = []
    for line in fusion_lines:
        shards = re.sub(r'Fusing | Category| Family| Attribute', '', line)
        shards = re.sub(r' or higher', '+', shards).split(' with ')

        shard1, shard2 = [[j.strip() for j in re.split(r' and|,| or', i) if j] for i in shards]

        if shard2[0] == "Moray Eel Shard": # Fire Eel Case
            return [{ 'input1': [ 'E11' ], 'input2': [ 'C52', 'R53', 'E31' ] }]
        if shard2[0] == "any Shard": # Apex Dragon Case
            return [{ 'input1': [ 'L30' ], 'input2': [ 'Any' ] }]


        def inputTypeOptions(input):
            groups = [i for i in input if i.lower().replace('+', '') in group_name_set]
            ids = [name_to_id[re.sub(r' Shards?', '', i)] for i in input if i not in groups]
            return [x for x in (groups, ids) if x]


        for i in inputTypeOptions(shard1):
            for j in inputTypeOptions(shard2):
                out.append({ 'input1': i, 'input2': j })

    return out


shard_data = {
    i[1]: {
        "name": i[2].replace(' Shard', ''),
        "attribute": i[3],
        "family": [j for j in i[6].split(', ') if j],
        "category": i[8],
        "skill": i[7],
        "fusion": {
            "special": getSpecialFusionRecipes([fusion_line for fusion_line in i[5] if fusion_line.startswith('Fusing')]),
        }
    }
for i in data}


# Exceptions
shard_data['R28']['category'] = 'Combat'  # Folf actually being Combat instead of Forest


shard_ids = [i for i in shard_data]
def getShardIDResult(shard_id):
    shard_idx = shard_ids.index(shard_id)
    category = shard_data[shard_id]['category']
    letter = shard_id[0]
    last_rarity_idx = shard_ids.index(shard_ids[::-1][[i[0] for i in shard_ids[::-1]].index(letter)])
    idx = shard_idx + 1
    for i in range(idx, last_rarity_idx + 1):
        if shard_data[shard_ids[i]]['category'] == category:
            return shard_ids[i]
    return 0


for shard in shard_data:
    shard_data[shard]['fusion']['id_result'] = getShardIDResult(shard)


# Formatting and Saving

json_str = json.dumps(shard_data, indent=4)

# Find multi-line arrays that only contain strings/short items and flatten them onto one line
# This regex looks for brackets containing quotes/words without nested brackets or newlines spanning too much
def flatten_short_lists(match):
    content = match.group(0)
    # Remove all newlines and extra spaces inside the brackets
    flattened = re.sub(r'\s+', ' ', content)
    # Restore nice spacing after commas
    flattened = re.sub(r',\s*', ', ', flattened)
    return flattened

# Target lists that contain string elements (like your inputs)
pattern = r'\[\s*"[^"]*"(?:\s*,\s*"[^"]*")*\s*\]'
formatted_json = re.sub(pattern, flatten_short_lists, json_str)

# Save or print
with open('shard_data.json', 'w', encoding='utf-8') as f:
    f.write(formatted_json)