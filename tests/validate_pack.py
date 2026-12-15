"""Structural regression checks; not a substitute for in-game rendering."""
import json
from pathlib import Path
import re
import unittest

PACK=Path(__file__).resolve().parents[1]/'[MTR3] Tokyu 5000 Series'
def load(p):return json.loads((PACK/p).read_text(encoding='utf-8'))

class PackTests(unittest.TestCase):
    def setUp(self):
        self.model=load('assets/mtr/tokyu_5000/tokyu_5000.bbmodel')
        self.props=load('assets/mtr/tokyu_5000/properties.json')
    def test_model(self):
        self.assertEqual(len(self.model['elements']),366)
        self.assertEqual(self.model['resolution'],{'width':600,'height':600})
        self.assertEqual(len(self.model['textures']),1)
        self.assertEqual(self.props['length'],19)
        for element in self.model['elements']:
            self.assertEqual(element['shade'],not element.get('mirror_uv',False))
        floor=self.model['elements'][0]
        self.assertLess(floor['from'][1],16)
        ids={e['uuid'] for e in self.model['elements']}
        names={g['name'] for g in self.model['outliner']}
        for g in self.model['outliner']:
            for child in g['children']:self.assertIn(child,ids)
        for p in self.props['parts']:self.assertIn(p['name'],names)
    def test_car_filters(self):
        def strength(text,car,total):
            result=0
            for token in text.split(','):
                if token=='%1':result=max(result,2)
                elif token and int(token) in (car+1,car-total):return 3
            return result
        for total in (3,4,6):
            for car in range(total):
                selected=[p for p in self.props['parts'] if strength(p['whitelisted_cars'],car,total)>=strength(p['blacklisted_cars'],car,total)]
                heads=[p for p in selected if p['name']=='head_exterior']
                self.assertEqual(len(heads),1 if car in (0,total-1) else 0)
                self.assertEqual(sum(len(p['positions']) for p in selected if p['name']=='door_left_exterior'),8)
                self.assertEqual(len([p for p in selected if p['name']=='side_display']),2)
                self.assertEqual(len([p for p in selected if p['name']=='pantograph']),2 if car==1 else 0)
        self.assertFalse(any('display' in p for p in self.props['parts']))
    def test_5050_four_car(self):
        props=load('assets/mtr/tokyu_5000/properties_5050_4car.json')
        self.assertEqual(props['length'],19)
        def strength(text,car):
            best=0
            for token in text.split(','):
                if token=='%1':best=max(best,2)
                elif token and int(token) in (car+1,car-4):return 3
            return best
        for car in range(4):
            selected=[p for p in props['parts'] if strength(p['whitelisted_cars'],car)>=strength(p['blacklisted_cars'],car)]
            self.assertEqual(len([p for p in selected if p['name']=='head_exterior']),1 if car in (0,3) else 0)
            self.assertEqual(sum(len(p['positions']) for p in selected if p['name']=='door_left_exterior'),8)
            pans=[p for p in selected if p['name']=='pantograph']
            self.assertEqual(len(pans),1 if car in (1,2) else 0)
            if pans:
                self.assertEqual(pans[0]['mirror'],car==2)
                self.assertEqual(pans[0]['positions'],[[0.0,120.0 if car==2 else -120.0]])
        trains=load('assets/mtr/mtr_custom_resources.json')['custom_trains']
        self.assertEqual(len(trains),3)
        self.assertEqual(trains['tokyu_5050_4car_test']['texture_id'],'mtr:tokyu_5000/tokyu_5050')
        self.assertEqual(trains['tokyu_5050_4car_test']['script_files'],['tokyu:scripts/led_white.js'])
        self.assertTrue((PACK/'assets/mtr/tokyu_5000/tokyu_5050.png').is_file())
        self.assertIn('0xFFFFFF',(PACK/'assets/tokyu/scripts/led_white.js').read_text())
    def test_mini_six_car(self):
        props=load('assets/mtr/tokyu_5000/properties_mini_6car.json')
        self.assertEqual(props['length'],9)
        for car in range(1,7):
            selected=[p for p in props['parts'] if str(car) in p['whitelisted_cars'].split(',')]
            self.assertEqual(len([p for p in selected if p['name']=='head_exterior']),int(car in (1,6)))
            for name,count in [('window_exterior',2),('door_exterior',4),('door_left_exterior',4),('door_right_exterior',4)]:
                self.assertEqual(sum(len(p['positions']) for p in selected if p['name']==name),count)
            pans=[p for p in selected if p['name']=='pantograph']
            self.assertEqual(len(pans),int(car in (2,5)))
            if pans:
                self.assertEqual(pans[0]['mirror'],car==5)
                self.assertEqual(pans[0]['positions'],[[0,-48 if car==2 else 48]])
            ac=[p for p in selected if p['name']=='aircon']
            self.assertEqual(len(ac),1)
            self.assertEqual(ac[0]['positions'],[[0,12 if car==2 else -12 if car==5 else 0]])
            for p in selected:
                for x,z in p['positions']:self.assertLessEqual(abs(z),64)
                if p['door_offset']!='NONE':
                    self.assertTrue(p['door_offset'].startswith('LEFT_' if p['mirror'] else 'RIGHT_'))
        trains=load('assets/mtr/mtr_custom_resources.json')['custom_trains']
        self.assertEqual(trains['tokyu_5000_mini_6car_test']['base_train_type'],'k_train_mini')
        # Compare front/number vertices against the standard model: 5 blocks inward.
        def geometry(name):
            return [json.loads(c) for c in re.findall(r'new DisplayHelper\((.*?)\);',(PACK/('assets/tokyu/scripts/'+name)).read_text(),re.S)]
        normal=geometry('led_geometry.js');mini=geometry('led_geometry_mini.js')
        self.assertEqual(normal[0],mini[0])
        for idx,shift in [(1,-5),(2,5)]:
            for old,new in zip(normal[idx]['slots'],mini[idx]['slots']):
                for a,b in zip(old['pos'][0],new['pos'][0]):
                    self.assertEqual(a[:2],b[:2]);self.assertAlmostEqual(a[2]+shift,b[2])
    def test_door_side_binding(self):
        for part in self.props['parts']:
            offset=part['door_offset']
            if offset!='NONE':
                self.assertTrue(offset.startswith('LEFT_' if part['mirror'] else 'RIGHT_'))
                self.assertTrue(offset.endswith('POSITIVE' if 'door_left_' in part['name'] else 'NEGATIVE'))
    def test_references(self):
        train=load('assets/mtr/mtr_custom_resources.json')['custom_trains']['tokyu_5000_prototype']
        for key in ('model','model_properties'):
            ns,p=train[key].split(':');self.assertTrue((PACK/'assets'/ns/p).is_file())
        ns,p=train['texture_id'].split(':');self.assertTrue((PACK/'assets'/ns/(p+'.png')).is_file())
        for ref in train['script_files']:
            ns,p=ref.split(':');self.assertTrue((PACK/'assets'/ns/p).is_file())
    def test_screen_normals(self):
        js=(PACK/'assets/tokyu/scripts/led_geometry.js').read_text()
        configs=re.findall(r'new DisplayHelper\((.*?)\);',js,re.S)
        self.assertEqual(len(configs),3)
        for c in configs:
            cfg=json.loads(c)
            for slot in cfg['slots']:
                for q in slot['pos']:
                    a=[q[1][i]-q[0][i] for i in range(3)]
                    b=[q[2][i]-q[0][i] for i in range(3)]
                    n=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
                    center=[sum(v[i] for v in q)/4 for i in range(3)]
                    self.assertGreater(n[0]*center[0]+n[2]*center[2],0,'Screen points inward')
                    self.assertGreater(center[1],2)
    def test_led_policy(self):
        js=(PACK/'assets/tokyu/scripts/led.js').read_text(encoding='utf-8')
        self.assertIn('"回送"',js)
        self.assertEqual(js.count('"number", "000"'),2)
        self.assertNotIn('ROUTE_NUMBER',js)
        self.assertIn('platforms.size() - 1',js)

if __name__=='__main__':unittest.main()
