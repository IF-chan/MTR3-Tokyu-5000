"""Convert the author's MTR4 pack to the MTR3 prototype. Python stdlib only.
Usage: python scripts/build_body.py SOURCE.zip
Does not alter the input. Generated files are confined to the resource-pack folder.
"""
import copy
import json
import math
from pathlib import Path
import sys
import zipfile
from release_catalogue import build_release

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / '[MTR3] Tokyu 5000 Series'

def emit(path, obj):
    p = PACK / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def rotate(v, angles):
    x,y,z=v
    a,b,c=map(math.radians, angles)
    y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a)
    x,z=x*math.cos(b)+z*math.sin(b),-x*math.sin(b)+z*math.cos(b)
    x,y=x*math.cos(c)-y*math.sin(c),x*math.sin(c)+y*math.cos(c)
    return [x,y,z]

def main(source):
    with zipfile.ZipFile(source) as archive:
        load=lambda name:json.loads(archive.read('assets/mtr/'+name))
        model=load('tokyu_5000_5050_5080.bbmodel')
        original=copy.deepcopy(model)
        groups={g['uuid']:g for g in model['groups']}
        def expand(node):
            if isinstance(node,str):return node
            g=copy.deepcopy(groups[node['uuid']])
            g['children']=[expand(child) for child in node['children']]
            g['visibility']=True
            return g
        model['outliner']=[expand(n) for n in model['outliner']]
        model.pop('groups',None)
        model['meta']['format_version']='4.10'
        model['name']='Tokyu 5000 MTR3 prototype'
        # MTR3's car origin already supplies the floor/rail baseline. Do not
        # copy MTR4 modelYOffset=1: doing so lifts the shell above native bogies.
        # DynamicTrainModel ignores mirror_uv and (historically) reads !shade
        # as the ModelPart UV mirror flag. Preserve the author's mirrored
        # zero-thickness panels or their textured face points into the car.
        for e in model['elements']:
            e['shade']=not e.get('mirror_uv',False)
            e['visibility']=True
        model['textures']=model['textures'][:1]
        model['textures'][0]['name']='tokyu_5000.png'
        model['textures'][0]['relative_path']='tokyu_5000.png'
        for key in ('reference_images','timeline_setups','unhandled_root_fields'):
            model.pop(key,None)
        emit('assets/mtr/tokyu_5000/tokyu_5000.bbmodel',model)
        (PACK/'assets/mtr/tokyu_5000/tokyu_5000.png').write_bytes(archive.read('assets/mtr/tokyu_5000.png'))
        (PACK/'pack.png').write_bytes(archive.read('pack.png'))
        emit('pack.mcmeta',{'pack':{'pack_format':15,'description':'Tokyu 5000 MTR3 prototype | Body: NonPlayerCharacter | ANTE LED overlay'}})
        vehicles=load('mtr_custom_resources.json')['vehicles']
        parts=[]
        conditions={'NORMAL':'ALL','ON_ROUTE_FORWARDS':'MOVING_FORWARDS','ON_ROUTE_BACKWARDS':'MOVING_BACKWARDS','DOORS_OPENED':'DOORS_OPEN'}
        for suffix,white,black in [('cab_forwards','1','%1'),('pantograph_trailer','2','%1,1,-1'),('trailer','','1,2,-1'),('cab_backwards','-1','%1')]:
            vehicle=next(v for v in vehicles if v['id']=='tokyu_5000_series_'+suffix)
            info=vehicle['models'][0]
            props=load(info['modelPropertiesResource'][4:])
            defs={d['name']:d for d in load(info['positionDefinitionsResource'][4:])['positionDefinitions']}
            for p in props['parts']:
                for name in p['names']:
                    for flipped,key in [(False,'positions'),(True,'positionsFlipped')]:
                        positions=[q for ref in p['positionDefinitions'] for q in defs[ref][key]]
                        if not positions:continue
                        assert all(q['y']==0 for q in positions)
                        # Native mirror flips X/Z geometry, with -X translation.
                        multiplier=p['doorZMultiplier']
                        # Source +X half becomes native -X: it is RIGHT in
                        # MTR3's door signal convention. Mirror is the LEFT side.
                        door='NONE' if multiplier==0 else ('LEFT' if flipped else 'RIGHT')+('_POSITIVE' if multiplier>0 else '_NEGATIVE')
                        parts.append({'name':name,'stage':'LIGHTS' if p['renderStage']=='LIGHT' else p['renderStage'],
                            'mirror':flipped,'skip_rendering_if_too_far':False,'door_offset':door,
                            'render_condition':conditions[p['condition']],
                            'positions':[[q['x'],q['z']] for q in positions],
                            'whitelisted_cars':white,'blacklisted_cars':black})
        emit('assets/mtr/tokyu_5000/properties.json',{'transport_mode':'TRAIN','length':19,'width':2,'door_max':11,'parts':parts})
        emit('assets/mtr/mtr_custom_resources.json',{'custom_trains':{'tokyu_5000_prototype':{
            'name':'Tokyu 5000 Series (Prototype / ANTE LED)', 'color':'20A288',
            'base_train_type':'k_train_small',
            'description':'Original model/texture: NonPlayerCharacter. MTR3 prototype: select 3 cars. Requires ANTE 1.1.0 for LED.',
            'wikipedia_article':'https://en.wikipedia.org/wiki/Tokyu_5000_series',
            'model':'mtr:tokyu_5000/tokyu_5000.bbmodel','model_properties':'mtr:tokyu_5000/properties.json',
            'texture_id':'mtr:tokyu_5000/tokyu_5000',
            'gangway_connection_id':'mtr:textures/entity/sp1900','train_barrier_id':'',
            'door_animation_type':'STANDARD','render_door_overlay':False,'rider_offset':0,
            'speed_sound_base_id':'k_train','speed_sound_count':66,'door_sound_base_id':'sp1900',
            'door_close_sound_time':0.5,'accel_sound_at_coast':False,'const_playback_speed':False,
            'script_files':['tokyu:scripts/led.js']}}})
        # Separate 5050 validation entry; retain the original 5000 unchanged.
        # Shared geometry/UV: the regular 5050 differs by its source livery.
        (PACK/'assets/mtr/tokyu_5000/tokyu_5050.png').write_bytes(archive.read('assets/mtr/tokyu_5050.png'))
        test_parts=[]
        for part in parts:
            if part['whitelisted_cars']=='2':
                # Source pantograph trailer has two pantograph instances.
                # A keeps the unflipped -120 instance, B the flipped +120.
                for car in ('2','3'):
                    if part['name']=='pantograph' and part['mirror'] != (car=='3'):
                        continue
                    new=copy.deepcopy(part)
                    new['whitelisted_cars']=car
                    new['blacklisted_cars']='%1,1,-1'
                    test_parts.append(new)
            elif part['whitelisted_cars']=='':
                new=copy.deepcopy(part)
                new['blacklisted_cars']='1,2,3,-1'
                test_parts.append(new)
            else:
                test_parts.append(copy.deepcopy(part))
        emit('assets/mtr/tokyu_5000/properties_5050_4car.json',
            {'transport_mode':'TRAIN','length':19,'width':2,'door_max':11,'parts':test_parts})
        registration_path=PACK/'assets/mtr/mtr_custom_resources.json'
        registration=json.loads(registration_path.read_text(encoding='utf-8'))
        test_train=copy.deepcopy(registration['custom_trains']['tokyu_5000_prototype'])
        test_train.update(name='Tokyu 5050 Series (4-car Test / Single Pantograph A+B)',
            color='EE86A7',texture_id='mtr:tokyu_5000/tokyu_5050',
            model_properties='mtr:tokyu_5000/properties_5050_4car.json',
            description='Select 4 cars: Cab + Single Pantograph A + Single Pantograph B + Cab. White LED including 000. Original assets: NonPlayerCharacter.',
            script_files=['tokyu:scripts/led_white.js'])
        registration['custom_trains']['tokyu_5050_4car_test']=test_train
        # Mini six-car validation: cab / single A / trailer / trailer /
        # single B / cab. Share full-size cross section; remove repeated bays.
        mini_parts=[]
        roles=[('1','1','%1',None),('2','2','%1',False),
               ('','3,4','%1',None),('2','5','%1',True),('-1','6','%1',None)]
        for source_role,white,black,panto_flip in roles:
            for source_part in parts:
                if source_part['whitelisted_cars']!=source_role:
                    continue
                part=copy.deepcopy(source_part)
                name=part['name']
                part['whitelisted_cars']=white
                part['blacklisted_cars']=black
                if name.startswith('window_'):
                    part['positions']=[[0,0]]
                elif name.startswith('door_'):
                    part['positions']=[[0,-40],[0,40]]
                elif name.startswith('doorlight_'):
                    part['positions']=[[0,0]]
                elif name=='pantograph':
                    if panto_flip is None or part['mirror']!=panto_flip:
                        continue
                    part['positions']=[[0,48 if panto_flip else -48]]
                elif name=='aircon':
                    # Air conditioner is 86 model units long. Offset away
                    # from the single pantograph, keeping both on the roof.
                    part['positions']=[[0,0 if panto_flip is None else (-12 if panto_flip else 12)]]
                else:
                    part['positions']=[[x,64 if z==144 else -64 if z==-144 else z]
                                       for x,z in part['positions']]
                mini_parts.append(part)
        emit('assets/mtr/tokyu_5000/properties_mini_6car.json',
            {'transport_mode':'TRAIN','length':9,'width':2,'door_max':11,'parts':mini_parts})
        mini_train=copy.deepcopy(registration['custom_trains']['tokyu_5000_prototype'])
        mini_train.update(name='Tokyu 5000 Mini (6-car Test / A-T-T-B)',
            base_train_type='k_train_mini',
            model_properties='mtr:tokyu_5000/properties_mini_6car.json',
            description='Select exactly 6 cars: Cab + Single Panto A + Trailer + Trailer + Single Panto B + Cab. Length 9, native MTR mini bogies. Original assets: NonPlayerCharacter.',
            script_files=['tokyu:scripts/led_mini.js'])
        registration['custom_trains']['tokyu_5000_mini_6car_test']=mini_train
        emit('assets/mtr/mtr_custom_resources.json',registration)
        # Build overlay vertices from the SAME cube transform used by MTR3.
        elements={e['uuid']:e for e in original['elements']}
        oldgroups={g['uuid']:g['name'] for g in original['groups']}
        screens={oldgroups[o['uuid']]:elements[o['children'][0]] for o in original['outliner'] if oldgroups[o['uuid']] in ['front_display','side_display','run_number_display']}
        def quad(name,flip,zoffset):
            e=screens[name]; f=e['from'];t=e['to'];origin=e['origin']
            # Source plane's NORTH face; map its top-left clockwise viewed outside.
            corners=[[t[0],t[1],f[2]],[t[0],f[1],f[2]],[f[0],f[1],f[2]],[f[0],t[1],f[2]]]
            result=[]
            for corner in corners:
                local=[corner[i]-origin[i] for i in range(3)]
                q=rotate(local,e.get('rotation',[0,0,0]))
                q=[q[i]+origin[i] for i in range(3)]
                # BB -> native model -> native mirror -> Jon RX(pi) -> ANTE.
                x,y,z=-q[0],q[1],-q[2]
                if flip:x,z=-x,-z
                z-=zoffset
                result.append([x/16,y/16,z/16])
            a=[result[1][i]-result[0][i] for i in range(3)]
            b=[result[2][i]-result[0][i] for i in range(3)]
            normal=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
            length=math.sqrt(sum(n*n for n in normal))
            return [[round(v[i]+normal[i]/length*0.0015,8) for i in range(3)] for v in result]
        def slot(name,area,quads):return {'name':name,'texArea':area,'offsets':[[0,0,0]],'pos':quads}
        configs={
            'SIDE':{'texSize':[512,154],'slots':[slot('destination',[0,0,512,154],[quad('side_display',False,0),quad('side_display',True,0)])]},
            'HEAD':{'texSize':[768,228],'slots':[slot('destination',[0,0,512,228],[quad('front_display',True,-144)]),slot('number',[512,0,256,192],[quad('run_number_display',True,-144)])]},
            'TAIL':{'texSize':[768,228],'slots':[slot('destination',[0,0,512,228],[quad('front_display',False,144)]),slot('number',[512,0,256,192],[quad('run_number_display',False,144)])]}}
        js='// Generated by scripts/build_body.py; coordinates in ANTE car space.\n'
        for name,cfg in configs.items():
            cfg.update(version=1,renderType='light')
            js+='var TOKYU_'+name+'_HELPER = new DisplayHelper('+json.dumps(cfg,indent=2)+');\n'
        target=PACK/'assets/tokyu/scripts/led_geometry.js'
        target.parent.mkdir(parents=True,exist_ok=True);target.write_text(js,encoding='utf-8')
        # Reuse side geometry; move front/number planes inward by five blocks.
        mini_configs=copy.deepcopy(configs)
        for label,shift in [('HEAD',-5),('TAIL',5)]:
            for s in mini_configs[label]['slots']:
                for face in s['pos']:
                    for vertex in face:
                        vertex[2]=round(vertex[2]+shift,8)
        mini_js='// Generated mini LED geometry: end offsets +/-64 model units.\n'
        for name,cfg in mini_configs.items():
            mini_js+='var TOKYU_'+name+'_HELPER = new DisplayHelper('+json.dumps(cfg,indent=2)+');\n'
        (PACK/'assets/tokyu/scripts/led_geometry_mini.js').write_text(mini_js,encoding='utf-8')
        manifest=build_release(archive,load,vehicles,PACK,emit,registration['custom_trains']['tokyu_5000_prototype'])
        (ROOT/'scripts/release_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('Generated release catalogue:',len(manifest),'entries; test registrations removed')

if __name__=='__main__':main(sys.argv[1])
