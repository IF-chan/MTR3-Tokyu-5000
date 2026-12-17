"""Release catalogue. H/E cab ends, T plain roof, A/B single panto, D double.
Normal layouts: Japanese/English Tokyu 5000 series formation tables.
Mini layouts are fictional adaptations requested by the user, not real sets.
"""
LIVERIES = {
    '5000': ('tokyu_5000_series', 'tokyu_5000.png', '5000 田园都市线', '20A288', 'FF9900'),
    '5050': ('tokyu_5050_series', 'tokyu_5050.png', '5050 东横线', 'EE86A7', 'FFFFFF'),
    '5080': ('tokyu_5080_series', 'tokyu_5080.png', '5080 目黑线', '0068B7', 'FFFFFF'),
    'green_frog': ('tokyu_5000_series_green_frog', 'tokyu_5000_green_frog.png', '5000 青蛙 Green Frog', '346C51', 'FF9900'),
    'enjoy_west': ('tokyu_5050_series_enjoy_west', 'tokyu_5050_enjoy_west.png', '5050 enjoy! WEST', '23468C', 'FFFFFF'),
}
NORMAL = [
    # Single pantographs are on the car-1 side (left in cited tables).
    ('5000', 'denentoshi_5101_10', '田园都市线 10节 · 5101F布置', 'H A T T D T T T D E', '5101-type; original four-door arrangement'),
    ('5000', 'denentoshi_standard_10', '田园都市线 10节 · 5102F以后布置', 'H T D T T T D T A E', 'Four-door replacement era; not historic six-door cars'),
    ('5050', 'toyoko_8', '东横线 8节', 'H T D T T T D E', 'Standard 5050 eight-car arrangement'),
    ('5050', 'toyoko_4000_10', '东横线 10节 · 4000番台', 'H T D T T A T T D E', 'Non-Q-SEAT 4000-series ten-car arrangement'),
    ('5080', 'meguro_original_6', '目黑线 6节 · 增编前', 'H A T T D E', 'Historical six-car arrangement before 2022 lengthening'),
    ('5080', 'meguro_8', '目黑线 8节 · 增编后', 'H A T A T T D E', 'Eight-car arrangement after 2022 lengthening'),
    ('green_frog', 'toyoko_5122_8', '东横线 8节 · 青蛙5122F', 'H T D T T T D E', 'Green Frog wrapping on 5122F'),
    ('enjoy_west', 'toyoko_4105_10', '东横线 10节 · enjoy! WEST 4105F', 'H T D T T A T T D E', 'N700-style wrapping on 4105F from May 2024'),
]

def catalogue():
    result=[]
    for livery in LIVERIES:
        for cars,layout in [(4,'H A B E'),(6,'H A T T B E')]:
            result.append(dict(id=f'tokyu_{livery}_mini_{cars}',livery=livery,
                name=f'{LIVERIES[livery][2]} · 迷你{cars}节',mini=True,
                layout=layout.split(),note='Fictional mini adaptation; not a real-world formation'))
    for livery,key,name,layout,note in NORMAL:
        result.append(dict(id=f'tokyu_{key}',livery=livery,name=name,mini=False,
            layout=layout.split(),note=note))
    return result
