"""Independent long-story evaluation; frozen entity model and no training."""
import random
from dataclasses import asdict
import torch
from lessons.mini_world import World,Event
from entity_tracker import predict_updates,update_features
from scripts.train_entity_tracker import feature_signature
from run_support import config_digest

PEOPLE=('Maya','Leo');ROOMS=('kitchen','garden','hall');OBJECT='key'
RENAME={'Maya':'Amir','Leo':'Zuri','key':'token','kitchen':'attic','garden':'cellar','hall':'studio'}


def materialize(events,people=PEOPLE,rooms=ROOMS,obj=OBJECT):
    world=World(people=tuple(people),rooms=tuple(rooms),objects=(obj,));names=sorted(people)+[obj]
    text=[];states=[];answers=[]
    for event in events:
        text.append(world.apply(event))
        states.append([world.location(p) for p in names[:2]]+[world.holders.get(obj,world.location(obj))])
        answers.append(world.location(obj))
    return {'names':names,'rooms':list(rooms),'story':'\n'.join(text),'events':[asdict(e) for e in events],
            'states':states,'answers':answers}


def build(seed=20260925,pairs_per_cell=12,lengths=(10,25,100)):
    rng=random.Random(seed);rows=[]
    for length in lengths:
        if length<10:raise ValueError('Stress stories require at least ten events')
        for mode in ('early_pickup','late_pickup','late_placement'):
            for pair_index in range(pairs_per_cell):
                holder=rng.choice(PEOPLE);other=next(p for p in PEOPLE if p!=holder);room=rng.choice(ROOMS)
                events=[]
                def move():events.append(Event('move',rng.choice(PEOPLE),rng.choice(ROOMS)))
                if mode=='early_pickup':
                    events=[Event('place',OBJECT,room),Event('move',holder,room),Event('pick_up',holder,OBJECT)]
                    while len(events)<length-3:move()
                elif mode=='late_pickup':
                    events=[Event('place',OBJECT,room)]
                    while len(events)<length-5:move()
                    events.extend([Event('move',holder,room),Event('pick_up',holder,OBJECT)])
                else:
                    while len(events)<length//3:move()
                    events.extend([Event('place',OBJECT,room),Event('move',holder,room),Event('pick_up',holder,OBJECT)])
                    while len(events)<length-3:move()
                base=rng.choice(ROOMS);destination=rng.choice([r for r in ROOMS if r!=base])
                events.extend([Event('move',holder,base),Event('move',other,base)])
                assert len(events)==length-1
                pair_id=f'{length}:{mode}:{pair_index}'
                for mover in (holder,other):
                    full=events+[Event('move',mover,destination)]
                    base_row=materialize(full)
                    for vocabulary in ('original','renamed'):
                        row=base_row
                        if vocabulary=='renamed':
                            mapped=[Event(e.action,RENAME[e.subject],RENAME[e.target]) for e in full]
                            row=materialize(mapped,[RENAME[p] for p in PEOPLE],list(reversed([RENAME[r] for r in ROOMS])),RENAME[OBJECT])
                        row=dict(row,length=length,mode=mode,vocabulary=vocabulary,
                                 pair_id=pair_id+':'+vocabulary,variant='holder_moves' if mover==holder else 'other_moves')
                        row['id']=config_digest({'story':row['story'],'names':row['names'],'rooms':row['rooms']})
                        rows.append(row)
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate stress story')
    return rows


@torch.inference_mode()
def rollout(model,rows):
    """Variable-length wrapper; observations/schema only, never gold state/events."""
    model.eval();history={r['id']:[] for r in rows};previous={r['id']:['unknown']*3 for r in rows}
    # Room vocabularies differ; keep each vocabulary batch separate.
    for vocabulary in sorted({tuple(r['rooms']) for r in rows}):
        group=[r for r in rows if tuple(r['rooms'])==vocabulary]
        observations={r['id']:r['story'].splitlines() for r in group}
        for step in range(max(len(v) for v in observations.values())):
            active=[r for r in group if step<len(observations[r['id']])]
            priors=[previous[r['id']] for r in active];events=[observations[r['id']][step] for r in active]
            states,answers=predict_updates(model,[r['names'] for r in active],list(vocabulary),priors,events)
            for r,prior,event,state,answer in zip(active,priors,events,states,answers):
                history[r['id']].append({'previous':prior,'event':event,'state':state,'answer':answer})
                previous[r['id']]=state
    return history


def score(rows,predictions):
    if len(predictions)!=len(rows) or set(predictions)!={r['id'] for r in rows}:raise ValueError('Prediction IDs differ')
    groups={};story_results={};errors=[]
    for r in rows:
        h=predictions[r['id']];lines=r['story'].splitlines()
        if len(h)!=len(lines):raise ValueError('Incomplete history')
        previous=['unknown']*3;state_matches=[];answer_matches=[]
        for i,t in enumerate(h):
            if t['previous']!=previous or t['event']!=lines[i]:raise ValueError('History did not use own state/event')
            state_matches.append(t['state']==r['states'][i]);answer_matches.append(t['answer']==r['answers'][i]);previous=t['state']
        story_results[r['id']]=answer_matches[-1]
        first=next((i+1 for i,(s,a) in enumerate(zip(state_matches,answer_matches)) if not (s and a)),None)
        if first is not None:
            errors.append({'id':r['id'],'length':r['length'],'mode':r['mode'],'vocabulary':r['vocabulary'],
                           'first_error_step':first,'expected_state':r['states'][first-1],
                           'expected_answer':r['answers'][first-1],'prediction':h[first-1]})
        for label in ('overall',f"length_{r['length']}",r['mode'],r['vocabulary'],f"{r['length']}:{r['mode']}:{r['vocabulary']}"):
            c=groups.setdefault(label,dict(stories=0,events=0,final_correct=0,states_correct=0,answers_correct=0,all_states_and_answers_correct=0))
            c['stories']+=1;c['events']+=len(h);c['final_correct']+=answer_matches[-1]
            c['states_correct']+=sum(state_matches);c['answers_correct']+=sum(answer_matches)
            c['all_states_and_answers_correct']+=all(state_matches) and all(answer_matches)
    pairs={}
    for r in rows:pairs.setdefault(r['pair_id'],[]).append(r)
    if any(len(v)!=2 or v[0]['answers'][-1]==v[1]['answers'][-1] for v in pairs.values()):raise ValueError('Invalid counterfactual pair')
    return {'groups':groups,'pairs':{'count':len(pairs),'both_correct':sum(all(story_results[r['id']] for r in pair) for pair in pairs.values())},'errors':errors}


def coverage(rows,training):
    full=set();nodes=set()
    for t in training:
        f,n=feature_signature(update_features(t['columns'],ROOMS,t['previous'],t['event']));full.add(f);nodes.update(n)
    seen_full=seen_nodes=count=0;unique_full=set();unique_nodes=set();noops=0
    for r in rows:
        previous=['unknown']*3
        for event,state in zip(r['story'].splitlines(),r['states']):
            f,n=feature_signature(update_features(r['names'],r['rooms'],previous,event))
            seen_full+=f in full;seen_nodes+=sum(x in nodes for x in n);count+=1
            unique_full.add(f);unique_nodes.update(n);noops+=state==previous;previous=state
    return {'events':count,'seen_full_inputs':seen_full,'seen_entity_inputs':seen_nodes,'entity_inputs':3*count,
            'unique_full_inputs':len(unique_full),'unseen_unique_full_inputs':len(unique_full-full),
            'unique_entity_inputs':len(unique_nodes),'unseen_unique_entity_inputs':len(unique_nodes-nodes),
            'no_state_change_events':noops}
