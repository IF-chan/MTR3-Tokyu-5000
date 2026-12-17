"""Build release entries from the supplied formations catalogue and original variants."""
import copy
from formations import LIVERIES, catalogue

CONDITIONS={'NORMAL':'ALL','ON_ROUTE_FORWARDS':'MOVING_FORWARDS','ON_ROUTE_BACKWARDS':'MOVING_BACKWARDS','DOORS_OPENED':'DOORS_OPEN'}

def entries():
    result=catalogue()
    for livery,info in LIVERIES.items():
        for mini in (False,True):
            result.append(dict(id=f'tokyu_{livery}_{"mini" if mini else "normal"}_flex',
                livery=livery,name=f'{info[2]} · {"迷你" if mini else "正常长度"}任意编组（中间车无弓）',
                mini=mini,layout=None,note='Flexible length; all intermediate cars have plain roofs'))
    return result

def source_parts(load,vehicles,livery,role):
    suffix={'H':'cab_forwards','E':'cab_backwards','T':'trailer','A':'pantograph_trailer','B':'pantograph_trailer','D':'pantograph_trailer'}[role]
    vehicle=next(v for v in vehicles if v['id']==LIVERIES[livery][0]+'_'+suffix)
    info=vehicle['models'][0]
    props=load(info['modelPropertiesResource'][4:])
    defs={d['name']:d for d in load(info['positionDefinitionsResource'][4:])['positionDefinitions']}
    result=[]
    for p in props['parts']:
        for name in p['names']:
            for flip,key in [(False,'positions'),(True,'positionsFlipped')]:
                pos=[q for ref in p['positionDefinitions'] for q in defs[ref][key]]
                if not pos:continue
                if name=='pantograph' and role in ('A','B') and flip!=(role=='B'):continue
                assert all(q['y']==0 for q in pos)
                mult=p['doorZMultiplier']
                result.append(dict(name=name,stage='LIGHTS' if p['renderStage']=='LIGHT' else p['renderStage'],
                    mirror=flip,skip_rendering_if_too_far=False,
                    door_offset='NONE' if mult==0 else ('LEFT' if flip else 'RIGHT')+('_POSITIVE' if mult>0 else '_NEGATIVE'),
                    render_condition=CONDITIONS[p['condition']],positions=[[q['x'],q['z']] for q in pos]))
    return result

def shorten(part,role):
    p=copy.deepcopy(part);name=p['name']
    if name.startswith('window_'):p['positions']=[[0,0]]
    elif name.startswith('door_'):p['positions']=[[x,z] for x,z in p['positions'] if abs(z)==40]
    elif name.startswith('doorlight_'):p['positions']=[[0,0]]
    elif name=='pantograph':p['positions']=[[0,48 if p['mirror'] else -48]]
    elif name=='aircon':p['positions']=[[0,12 if role=='A' else -12 if role=='B' else 0]]
    else:p['positions']=[[x,64 if z==144 else -64 if z==-144 else z] for x,z in p['positions']]
    return p

def build_release(archive,load,vehicles,pack,emit,base):
    trains={};manifest=[]
    for livery,info in LIVERIES.items():
        (pack/'assets/mtr/tokyu_5000'/info[1]).write_bytes(archive.read('assets/mtr/'+info[1]))
    for entry in entries():
        parts=[];layout=entry['layout'];mini=entry['mini']
        if layout:
            rules=[(role,str(i+1),'%1') for i,role in enumerate(layout)]
        else:
            rules=[('H','1','%1'),('T','',''),('E','-1','%1')]
        # Cab-specific door replacements (e.g. enjoy! WEST) must replace,
        # not overlap, the trailer's door at the same side and position.
        replacements=[]
        if layout is None:
            for end_role,car_filter in [('H','1'),('E','-1')]:
                for special in source_parts(load,vehicles,entry['livery'],end_role):
                    if special['name'].startswith('door_') and special['name'].endswith('_head'):
                        special=shorten(special,end_role) if mini else special
                        for position in special['positions']:
                            replacements.append((special['name'][:-5],special['mirror'],position,car_filter))
        for role,white,black in rules:
            for part in source_parts(load,vehicles,entry['livery'],role):
                p=shorten(part,role) if mini else copy.deepcopy(part)
                if not p['positions']:continue
                # Single-car flex: omit inner gangway ends; combine both cabs
                # without double-rendering the common cabin body.
                if layout is None:
                    cab=p['name'].startswith('head_') or (p['name'].startswith('door_') and p['name'].endswith('_head')) or p['name'] in ('headlights','tail_lights','front_display','run_number_display')
                    if role in ('H','E') and not cab:continue
                    if role=='T' and p['name'].startswith('end_'):
                        # Replace each outward gangway end with its cab. Works
                        # for one car too: both gangway ends are then omitted.
                        p['blacklisted_cars']='1' if not p['mirror'] else '-1'
                    if role=='T' and any(r[0]==p['name'] for r in replacements):
                        for position in p['positions']:
                            split=copy.deepcopy(p)
                            split['positions']=[position]
                            split['whitelisted_cars']=white
                            split['blacklisted_cars']=','.join(r[3] for r in replacements
                                if r[0]==p['name'] and r[1]==p['mirror'] and r[2]==position)
                            parts.append(split)
                        continue
                p['whitelisted_cars']=white
                p.setdefault('blacklisted_cars',black)
                parts.append(p)
        prop=f'assets/mtr/tokyu_5000/formations/{entry["id"]}.json'
        emit(prop,dict(transport_mode='TRAIN',length=9 if mini else 19,width=2,door_max=11,parts=parts))
        info=LIVERIES[entry['livery']]
        train=copy.deepcopy(base)
        script='led_mini_white.js' if mini and info[4]=='FFFFFF' else 'led_mini.js' if mini else 'led_white.js' if info[4]=='FFFFFF' else 'led.js'
        train.update(name=entry['name'],color=info[3],texture_id='mtr:tokyu_5000/'+info[1][:-4],
            model_properties='mtr:tokyu_5000/formations/'+entry['id']+'.json',
            base_train_type='k_train_mini' if mini else 'k_train_small',
            script_files=['tokyu:scripts/'+script],
            description=('Select '+str(len(layout))+' cars. ' if layout else 'Any car count; plain intermediate roofs. ')+entry['note']+' | Original assets: NonPlayerCharacter')
        trains[entry['id']]=train
        manifest.append(dict(entry,car_count=len(layout) if layout else None))
    emit('assets/mtr/mtr_custom_resources.json',{'custom_trains':trains})
    emit('pack.mcmeta',{'pack':{'pack_format':15,'description':'Tokyu 5000 / 5050 / 5080 | MTR3 | Body: NonPlayerCharacter | ANTE LED'}})
    # Only explicitly superseded, generated test configurations are removed.
    for name in ['properties.json','properties_5050_4car.json','properties_mini_6car.json']:
        (pack/'assets/mtr/tokyu_5000'/name).unlink(missing_ok=True)
    return manifest
