"""Fixed legal multi-object stress cases and independent simulator labels."""
import random
from dataclasses import asdict
from lessons.mini_world import World,Event
from run_support import config_digest

PEOPLE=['Maya','Leo'];ROOMS=['kitchen','garden','hall'];OBJECTS=['key','book','coin','cup']
RENAME=dict(zip(PEOPLE+ROOMS+OBJECTS,['Amir','Zuri','attic','cellar','studio','token','scroll','badge','vase']))


def materialize(events,people,objects,rooms):
    world=World(tuple(people),tuple(rooms),tuple(objects));text=[];states=[];answers=[]
    for e in events:
        text.append(world.apply(e));states.append([world.location(p) for p in people]+[world.holders.get(o,world.location(o)) for o in objects])
        answers.append({o:world.location(o) for o in objects})
    row=dict(people=list(people),objects=list(objects),rooms=list(rooms),story='\n'.join(text),events=[asdict(e) for e in events],states=states,answers=answers)
    row['id']=config_digest(dict(story=row['story'],people=people,objects=objects,rooms=rooms));return row


def build(seed=20261008):
    rng=random.Random(seed);rows=[]
    for count in (2,3,4):
        objects=OBJECTS[:count]
        for length in (25,100):
            for mode in ('shared_carrier','split_carriers','handoff'):
                index=0;attempts=0
                while index<8:
                    attempts+=1
                    if attempts>1000:raise ValueError('Duplicate generator stalled')
                    room=rng.choice(ROOMS);p=rng.choice(PEOPLE);q=next(x for x in PEOPLE if x!=p)
                    events=[Event('move',p,room),Event('move',q,room)]
                    for j,obj in enumerate(objects):
                        holder=p if mode=='shared_carrier' or j%2==0 else q
                        events.extend([Event('place',obj,room),Event('pick_up',holder,obj)])
                    if mode=='handoff':events.extend([Event('drop',p,objects[0]),Event('pick_up',q,objects[0])])
                    world=World(tuple(PEOPLE),tuple(ROOMS),tuple(objects))
                    for e in events:world.apply(e)
                    # Random legal movement / pickup / drop prefix.
                    while len(events)<length-7:
                        options=[Event('move',person,r) for person in PEOPLE for r in ROOMS]
                        options += [Event('drop',holder,obj) for obj,holder in world.holders.items()]
                        options += [Event('pick_up',person,obj) for obj in objects if obj not in world.holders for person in PEOPLE if world.location(person)==world.location(obj)]
                        e=rng.choice(options);world.apply(e);events.append(e)
                    focus=objects[index%count]
                    # Normalize focus to a loose object; filler move keeps suffix length fixed.
                    e=Event('drop',world.holders[focus],focus) if focus in world.holders else Event('move',q,world.location(q))
                    world.apply(e);events.append(e);base=world.location(focus)
                    for e in (Event('move',p,base),Event('pick_up',p,focus),Event('move',q,base)):
                        world.apply(e);events.append(e)
                    # One harmless filler, then drop-vs-keep and move away.
                    events.append(Event('move',q,base));dest=rng.choice([r for r in ROOMS if r!=base])
                    group=[]
                    for dropped in (True,False):
                        full=events+[Event('drop',p,focus) if dropped else Event('move',q,base),Event('move',p,dest)]
                        assert len(full)==length
                        for renamed in (False,True):
                            es=[Event(e.action,RENAME[e.subject],RENAME[e.target]) for e in full] if renamed else full
                            people=list(reversed([RENAME[x] for x in PEOPLE])) if renamed else PEOPLE
                            objs=list(reversed([RENAME[x] for x in objects])) if renamed else objects
                            rooms=list(reversed([RENAME[x] for x in ROOMS])) if renamed else ROOMS
                            r=materialize(es,people,objs,rooms)
                            r.update(count=count,length=length,mode=mode,vocabulary='renamed' if renamed else 'original',focus=RENAME[focus] if renamed else focus,
                                     pair_id=f'{count}:{length}:{mode}:{index}:{renamed}',variant='drop' if dropped else 'keep')
                            group.append(r)
                    if not ({r['id'] for r in group}&{r['id'] for r in rows}):rows.extend(group);index+=1
    return rows


def score(rows,predictions):
    if set(predictions)!={r['id'] for r in rows}:raise ValueError('IDs differ')
    groups={};correct={};pairs={};noninterference=dict(checks=0,correct=0)
    from multi_object_tracker import parse_event
    for r in rows:
        hist=predictions[r['id']];lines=r['story'].splitlines()
        if len(hist)!=len(lines):raise ValueError('Incomplete history')
        prior=['unknown']*(2+len(r['objects']));matches=[]
        for i,t in enumerate(hist):
            if t['previous']!=prior or t['event']!=lines[i]:raise ValueError('Not own-state rollout')
            matches.append(t['state']==r['states'][i] and t['answers']==r['answers'][i])
            action,subject,target=parse_event(t['event'],r['people'],r['objects'],r['rooms'])
            if action!='move':
                touched=subject if action=='place' else target
                for j,obj in enumerate(r['objects']):
                    if obj!=touched:
                        noninterference['checks']+=1;noninterference['correct']+=t['state'][j+2]==prior[j+2] and (i==0 or t['answers'][obj]==hist[i-1]['answers'][obj])
            prior=t['state']
        correct[r['id']]=all(matches);pairs.setdefault(r['pair_id'],[]).append(r)
        for key in ('overall',f"objects_{r['count']}",f"{r['count']}:{r['length']}:{r['mode']}:{r['vocabulary']}"):
            g=groups.setdefault(key,dict(stories=0,events=0,complete_correct=0,event_correct=0,final_correct=0))
            g['stories']+=1;g['events']+=len(hist);g['complete_correct']+=all(matches);g['event_correct']+=sum(matches);g['final_correct']+=hist[-1]['answers']==r['answers'][-1]
    if any(len(v)!=2 or v[0]['answers'][-1][v[0]['focus']]==v[1]['answers'][-1][v[1]['focus']] for v in pairs.values()):raise ValueError('Bad counterfactual pairs')
    return dict(groups=groups,pairs=dict(count=len(pairs),both_complete_correct=sum(all(correct[r['id']] for r in pair) for pair in pairs.values())),noninterference=noninterference)
