"""Release catalogue regression tests. No Minecraft renderer is simulated."""
import json
from pathlib import Path
import sys
import unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_catalogue import entries
from formations import LIVERIES
PACK=ROOT/'[MTR3] Tokyu 5000 Series'
def load(p):return json.loads((PACK/p).read_text(encoding='utf-8'))
def strength(text,car,total):
    best=0
    for token in text.split(','):
        if token=='%1':best=max(best,2)
        elif token and int(token) in (car+1,car-total):return 3
    return best
def select(parts,car,total):return [p for p in parts if strength(p['whitelisted_cars'],car,total)>=strength(p['blacklisted_cars'],car,total)]
class ReleaseTests(unittest.TestCase):
    def test_catalogue(self):
        trains=load('assets/mtr/mtr_custom_resources.json')['custom_trains']
        self.assertEqual(set(trains),{e['id'] for e in entries()})
        self.assertEqual(len(trains),28)
        for key,t in trains.items():
            self.assertNotIn('test',key);self.assertNotIn('prototype',key)
            for resource in [t['model'],t['model_properties'],t['texture_id']+'.png']+t['script_files']:
                ns,path=resource.split(':');self.assertTrue((PACK/'assets'/ns/path).is_file(),resource)
    def test_all_formations(self):
        trains=load('assets/mtr/mtr_custom_resources.json')['custom_trains']
        for entry in entries():
            with self.subTest(entry=entry['id']):
                p=load('assets/mtr/'+trains[entry['id']]['model_properties'][4:])
                self.assertEqual(p['length'],9 if entry['mini'] else 19)
                for total in ([len(entry['layout'])] if entry['layout'] else [1,2,3,4,6,8,10,16]):
                    for car in range(total):
                        active=select(p['parts'],car,total)
                        count=lambda name:sum(len(x['positions']) for x in active if x['name']==name)
                        self.assertEqual(count('head_exterior'),2 if total==1 else int(car in (0,total-1)))
                        self.assertEqual(count('window_exterior'),2 if entry['mini'] else 6)
                        self.assertEqual(count('door_left_exterior')+count('door_left_exterior_head'),4 if entry['mini'] else 8)
                        self.assertEqual(count('side_display'),2)
                        role=entry['layout'][car] if entry['layout'] else 'T'
                        self.assertEqual(count('pantograph'),{'A':1,'B':1,'D':2}.get(role,0))
                        if total==1:self.assertEqual(count('end_exterior'),0)
                        for x in active:
                            if x['name']=='pantograph':
                                if role in ('A','B'):self.assertEqual(x['mirror'],role=='B')
                                self.assertEqual(abs(x['positions'][0][1]),48 if entry['mini'] else 120)
                            if x['door_offset']!='NONE':self.assertTrue(x['door_offset'].startswith('LEFT' if x['mirror'] else 'RIGHT'))
    def test_flex_end_positions_and_door_overlap(self):
        trains=load('assets/mtr/mtr_custom_resources.json')['custom_trains']
        for e in entries():
            if e['layout']:continue
            p=load('assets/mtr/'+trains[e['id']]['model_properties'][4:])
            limit=64 if e['mini'] else 144
            for total in (1,2,3,6,10,16):
                for car in range(total):
                    active=select(p['parts'],car,total)
                    for family in ('exterior','interior','handrail'):
                        ends=[z for x in active if x['name']=='end_'+family for _,z in x['positions']]
                        cabs=[z for x in active if x['name']=='head_'+family for _,z in x['positions']]
                        self.assertFalse(set(ends)&set(cabs),(e['id'],total,car,'overlapping cab/gangway'))
                        self.assertEqual(sorted(ends+cabs),[-limit,limit],(e['id'],total,car,'missing end'))
                    for side in ('left','right'):
                        occupied=[]
                        for x in active:
                            if x['name'] in ('door_'+side+'_exterior','door_'+side+'_exterior_head'):
                                occupied.extend((x['mirror'],tuple(pos)) for pos in x['positions'])
                        self.assertEqual(len(occupied),len(set(occupied)),'overlapping door variants')
                        self.assertEqual(len(occupied),4 if e['mini'] else 8)
                    if e['livery']=='enjoy_west' and not e['mini']:
                        special=sum(len(x['positions']) for x in active if x['name'].endswith('_exterior_head'))
                        self.assertEqual(special,4 if total==1 else 2 if car in (0,total-1) else 0)
    def test_livery_parts_and_colors(self):
        trains=load('assets/mtr/mtr_custom_resources.json')['custom_trains']
        for e in entries():
            t=trains[e['id']];info=LIVERIES[e['livery']]
            self.assertEqual(t['texture_id'],'mtr:tokyu_5000/'+info[1][:-4])
            self.assertEqual('white' in t['script_files'][0],info[4]=='FFFFFF')
            p=load('assets/mtr/'+t['model_properties'][4:])
            if e['livery']=='enjoy_west' and not e['mini'] and e['layout']:
                self.assertTrue(any(x['name']=='door_left_exterior_head' for x in p['parts']))
    def test_model_and_cleanup(self):
        m=load('assets/mtr/tokyu_5000/tokyu_5000.bbmodel')
        self.assertEqual(len(m['elements']),366)
        for e in m['elements']:self.assertEqual(e['shade'],not e.get('mirror_uv',False))
        for n in ['properties.json','properties_5050_4car.json','properties_mini_6car.json']:
            self.assertFalse((PACK/'assets/mtr/tokyu_5000'/n).exists())
if __name__=='__main__':unittest.main()
