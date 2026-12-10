import requests
import json
import re
import tabulate
import ast


letter_order = {'C': 0, 'U': 1, 'R': 2, 'E': 3, 'L': 4}

blacklist = {
    ('C20', 'R10', 'R46'),
    ('U11', 'R10', 'R46')
}

instant_buy = False
instant_sell = False
optimal_income = True


def custom_sort_key(item):
    match = re.match(r"^([A-Z])(\d+)$", item)
    if match:
        letter = match.group(1)
        number = int(match.group(2))
        
        letter_rank = letter_order.get(letter, 99)
        
        # Python evaluates tuples element-by-element: letter_rank first, number second
        return (letter_rank, number)
    return (99, 0)


def getBzData():
    with open('bz-data.json', 'w') as f:
        bz = requests.get("https://api.hypixel.net/v2/skyblock/bazaar").json()
        json.dump(bz, f, indent=4)


def transformedBzData():
    with open('bz-data.json', 'r') as f:
        data = json.load(f)

    data = data['products']
    data_filtered = {key: value for key, value in data.items() if key.startswith('SHARD_')}
    data_remodeled = {}
    for key, value in data_filtered.items():
        buy_offer = None
        sell_offer = None

        for offer in value['sell_summary']:
            if not buy_offer or offer['pricePerUnit'] > buy_offer: buy_offer = offer['pricePerUnit']
        for offer in value['buy_summary']:
            if not sell_offer or offer['pricePerUnit'] < sell_offer: sell_offer = offer['pricePerUnit']

        if buy_offer == None: buy_offer = sell_offer
        if sell_offer == None: sell_offer = buy_offer

        if (sell_offer - buy_offer) / sell_offer > 0.1: buy_offer = 0.99 * sell_offer

        temp = {
            'buy_offer': round(buy_offer, 1),
            'sell_offer': round(sell_offer, 1),
            'insta_buy_volume': value['quick_status']['buyMovingWeek'],
            'insta_sell_volume': value['quick_status']['sellMovingWeek']
        }

        data_remodeled[key] = temp

    with open('transformed-bz-data.json', 'w') as f:
        json.dump(data_remodeled, f, indent=4)


def combinedShardData():
    with open('shard_data/shard-data.json', 'r') as f:
        data = json.load(f)
    
    with open('transformed-bz-data.json', 'r') as f:
        bz_data = json.load(f)

    for key, value in data.items():
        data[key]['buy_offer'] = bz_data[data[key]['internal_id']]['buy_offer']
        data[key]['sell_offer'] = bz_data[data[key]['internal_id']]['sell_offer']
        data[key]['insta_buy_volume'] = bz_data[data[key]['internal_id']]['insta_buy_volume']
        data[key]['insta_sell_volume'] = bz_data[data[key]['internal_id']]['insta_sell_volume']
        if instant_buy:
            data[key]['min_cost'] = bz_data[data[key]['internal_id']]['sell_offer']
        else:
            data[key]['min_cost'] = bz_data[data[key]['internal_id']]['buy_offer']
        if instant_sell:    
            data[key]['roi'] = round(((data[key]['buy_offer'] / data[key]['min_cost']) - 1) * 100, 2)
            data[key]['profit'] = round(data[key]['buy_offer'] - data[key]['min_cost'], 2)
        else:
            data[key]['roi'] = round(((data[key]['sell_offer'] / data[key]['min_cost']) - 1) * 100, 2)
            data[key]['profit'] = round(data[key]['sell_offer'] - data[key]['min_cost'], 2)
        data[key]['best_fusion'] = []
        data[key]['best_fusion_type'] = None
    
    with open('combined-shard-data.json', 'w') as f:
        json.dump(data, f, indent=4)


def findFusionPrice(input1, input2, output, fusion_type):
    output_amount = 1 if fusion_type == 'id_fusion' else 2
    if instant_buy:
        input1_price = input1['sell_offer'] if input1['min_cost'] == None else input1['min_cost']
        input2_price = input2['sell_offer'] if input2['min_cost'] == None else input2['min_cost']
    else:
        input1_price = input1['buy_offer'] if input1['min_cost'] == None else input1['min_cost']
        input2_price = input2['buy_offer'] if input2['min_cost'] == None else input2['min_cost']

    output_cost = round(((input1_price * input1['fuse_amount']) + (input2_price * input2['fuse_amount'])) / output_amount, 2)

    if instant_sell:
        profit = round(output['buy_offer'] - output_cost, 2)
        roi = round(((output['buy_offer'] / output_cost) - 1) * 100, 2)
    else:
        profit = round(output['sell_offer'] - output_cost, 2)
        roi = round(((output['sell_offer'] / output_cost) - 1) * 100, 2)
    
    # print(f"\n{input1['internal_id']} {input2['internal_id']} {output['internal_id']}\n{input1['min_cost']} {input2['min_cost']} {output['min_cost']} {output_cost}\n")

    if output_cost < output['min_cost']:
        return output_cost, [input1['internal_id'], input2['internal_id']], profit, roi, True
    else:   
        return output['min_cost'], output['best_fusion'], output['profit'], output['roi'], False


def findValidInputShards(input1_properties, input2_properties, data):
    pattern = r'^[A-Z]\d+$'
    families = {'Amphibian', 'Arctic', 'Axolotl', 'Bird', 'Bug', 'Cave Dweller', 'Croco', 'Demon', 'Dragon', 'Drowned', 'Eel', 'Elemental', 'Frog', 'Lapis', 'Lizard', 'Panda', 'Phantom', 'Reptile', 'Scaled', 'Serpent', 'Shulker', 'Spider', 'Squid', 'Treasure Fish', 'Tropical Fish', 'Turtle', 'Unknown'}

    input1_shards = set()
    input2_shards = set()

    input1_shards = {i for i in input1_properties if re.match(pattern, i)}
    input1_properties = [i for i in input1_properties if not re.match(pattern, i)]

    input2_shards = {i for i in input2_properties if re.match(pattern, i)}
    input2_properties = [i for i in input2_properties if not re.match(pattern, i)]

    if (not input1_properties and not input2_properties) and (len(input1_shards) == len(input2_shards)):
        input1_shards = {i: shard for i, shard in enumerate(sorted(input1_shards, key=custom_sort_key))}
        input2_shards = {i: shard for i, shard in enumerate(sorted(input2_shards, key=custom_sort_key))}
        return input1_shards, input2_shards
    

    def match_properties(value, properties):
        if not properties: return False
        for i in properties:
            if i in ['Forest', 'Water', 'Combat'] and i != value['category']: return False
            if i in ['Mining'] and i != value['type']: return False
            if i.startswith(('common', 'uncommon', 'rare', 'epic', 'legendary')):
                if i in ['common', 'uncommon', 'rare', 'epic', 'legendary'] and i != value['rarity']: return False
                if i == 'uncommon<' and value['rarity']  in ['common']: return False
                if i == 'rare<' and value['rarity']  in ['common', 'uncommon']: return False
                if i == 'epic<' and value['rarity']  in ['common', 'uncommon', 'rare']: return False
                if i == 'legendary<' and value['rarity']  in ['common', 'uncommon', 'rare', 'epic']: return False
            if i in families and i not in value['family']: return False
        return True
    

    for key, value in data.items():
        if match_properties(value, input1_properties): input1_shards.add(key)
        if match_properties(value, input2_properties): input2_shards.add(key)
    
    return sorted(list(input1_shards), key=custom_sort_key), sorted(list(input2_shards), key=custom_sort_key)


def minCostOfAll():
    with open('combined-shard-data.json', 'r') as f:
        data = json.load(f)

    fusions = {}
    for key, value in data.items():
        if value['special_fusion'] != {}:
            input1_shards, input2_shards = findValidInputShards(value['special_fusion']['input1'], value['special_fusion']['input2'], data)
            fusions[key] = (input1_shards, input2_shards)

    count = 0

    for i in range(10):
        count += 1
        print(count)
        flag1 = False
        for key, value in data.items():
            # print("-"*25 + "\n" + data[key]['name'] + "\n" + "-"*25 + "\n")

            if key in fusions:
                # print('a', end=" ")
                input1_shards, input2_shards = fusions[key]

                if isinstance(input1_shards, list):
                    for i in input1_shards:
                        for j in input2_shards:
                            if (i, j, key) in blacklist: continue
                            data[key]['min_cost'], data[key]['best_fusion'], data[key]['profit'], data[key]['roi'], flag2 = findFusionPrice(data[i], data[j], data[key], 'special_fusion')
                            if flag2:
                                data[key]['best_fusion_type'] = 'special_fusion'
                                flag1 = True

                elif isinstance(input1_shards, dict):
                    for k in input1_shards.keys():
                        data[key]['min_cost'], data[key]['best_fusion'], data[key]['profit'], data[key]['roi'], flag2 = findFusionPrice(data[input1_shards[k]], data[input2_shards[k]], data[key], 'special_fusion')
                        if flag2: 
                            data[key]['best_fusion_type'] = 'special_fusion'
                            flag1 = True

            elif value['id_fusion'] != []:
                # print('b', end=" ")
                for i in value['id_fusion']:
                    for j in data.keys():
                        data[key]['min_cost'], data[key]['best_fusion'], data[key]['profit'], data[key]['roi'], flag2 = findFusionPrice(data[i], data[j], data[key], 'id_fusion')
                        if flag2: 
                            data[key]['best_fusion_type'] = 'id_fusion'
                            flag1 = True
        # print()
        # if not flag1: break
    
    with open('complete-shard-data.json', 'w') as f:
        json.dump(data, f, indent=4)


def finalOrganizing():
    with open('complete-shard-data.json', 'r') as f:
        data = json.load(f)
    

    internal_to_id = {v['internal_id']: k for k, v in data.items() if 'internal_id' in v}

    def findFamilyTree(shard_id):
        shard = data[internal_to_id[shard_id]]
        fusion = shard.get('best_fusion')

        if not fusion or shard['profit'] < 0:
            return {}
        
        if isinstance(fusion, dict):
            return fusion
        
        if isinstance(fusion, list):
            temp = {}
            for i in fusion:
                temp[i] = temp.get(i, 0) + data[internal_to_id[i]]['fuse_amount']
            return {f"{parent}|{amount}": findFamilyTree(parent) for parent, amount in temp.items()}


    for key, shard in data.items():
        if isinstance(shard['best_fusion'], list):
            # print('\n', shard['internal_id'], shard['best_fusion'], end=" ")
            data[key]['best_fusion'] = findFamilyTree(shard['internal_id'])
            # print(data[key]['best_fusion'])

    with open('complete-shard-data.json', 'w') as f:
        json.dump({str(k): v for k, v in data.items()}, f, indent=4)


def printBestFusions():
    with open('complete-shard-data.json', 'r') as f:
        data = json.load(f)

    internal_quick_lookup = {v['internal_id']: [v['name'], v['fuse_amount'], v['best_fusion_type'], k] for k, v in data.items() if 'internal_id' in v}

    data_best = {k: v for k, v in data.items() if v['best_fusion'] and v['profit'] > 0}

    output = []
    for key, value in data_best.items():
        fusion_shards = [internal_quick_lookup[i.split('|')[0]][:2] for i in value['best_fusion'].keys()]
        if len(fusion_shards) == 1:
            fusion_shards = fusion_shards + fusion_shards

        best_fusion = f"{fusion_shards[0][1]} {fusion_shards[0][0]} + {fusion_shards[1][1]} {fusion_shards[1][0]}"


        if optimal_income:
            if not instant_buy:
                input_shards = {}

                def findInputShards(shard_tree, amount, fusion_type):
                    for k, v in shard_tree.items():
                        k = k.split('|')
                        if not v:
                            input_shards[k[0]] = input_shards.get(k[0], 0) + amount * (int(k[1]) / (2 if fusion_type == 'special_fusion' else 1))
                        else:
                            findInputShards(v, amount * (int(k[1]) / (2 if fusion_type == 'special_fusion' else 1)), internal_quick_lookup[k[0]][2])
                
                findInputShards(value['best_fusion'], 1, value['best_fusion_type'])

                # print(value['internal_id'], input_shards)
            
                min_buy_offer_fill_rate = min([data[internal_quick_lookup[k][3]]['insta_sell_volume'] / v for k, v in input_shards.items()])

            if not instant_sell:
                sell_offer_fill_rate = value['insta_buy_volume']
                
            if instant_sell & instant_buy:
                offer_fill_rate = 1
            elif not instant_sell and not instant_buy:
                offer_fill_rate = (sell_offer_fill_rate * min_buy_offer_fill_rate) / (sell_offer_fill_rate + min_buy_offer_fill_rate)
            elif not instant_sell:
                offer_fill_rate = sell_offer_fill_rate
            elif not instant_buy:
                offer_fill_rate = min_buy_offer_fill_rate

            income_score = value['roi'] * offer_fill_rate

            if instant_sell:
                output.append([key, value['name'], best_fusion, value['buy_offer'], value['min_cost'], value['profit'], value['roi'], income_score])
            else:
                output.append([key, value['name'], best_fusion, value['sell_offer'], value['min_cost'], value['profit'], value['roi'], income_score])

        else:
            if instant_sell:
                output.append([key, value['name'], best_fusion, value['buy_offer'], value['min_cost'], value['profit'], value['roi']])
            else:
                output.append([key, value['name'], best_fusion, value['sell_offer'], value['min_cost'], value['profit'], value['roi']])


    output = sorted(output, key=lambda x: x[-1], reverse=True)
    
    # if optimal_income: output = [i[:-1] for i in output]

    table = tabulate.tabulate(output, ['ID', 'Name', 'Best Fusion', 'Sell Price', 'Min Cost', 'Profit', 'ROI', 'Score'], tablefmt='github', intfmt=",", floatfmt=",.1f")

    with open('output.txt', 'w') as f:
        f.write(table)



getBzData()
print("BZ")

transformedBzData()
print("Transform")

combinedShardData()
print("Combine")

minCostOfAll()
print("Black Magic")

finalOrganizing()
print('OCD')

printBestFusions()
print("Output")