"""Canonical-format learned tracking extension; simulator used only for labels."""
import itertools
import random
import re
import torch
from torch import nn
import entity_tracker as base
from lessons.mini_world import World,Event
from run_support import config_digest

PEOPLE=('Maya','Leo');ROOMS=('kitchen','garden','hall');OBJ='key'


def parse_event(text,names,rooms):
    match=re.fullmatch(r'([A-Za-z]+) drops the ([A-Za-z]+)\.',text)
    if match:
        person,obj=match.groups()
        if person in names[:2] and obj==names[2]:return 'drop',person,obj
        raise ValueError('Undeclared drop reference')
    return base.parse_event(text,names,rooms)


def features(names,rooms,state,text):
    action,subject,target=parse_event(text,names,rooms)
    surrogate=f'{subject} picks up the {target}.' if action=='drop' else text
    x=base.update_features(names,rooms,state,surrogate)
    if action=='drop':x[:,:,5:8]=0
    # Generic relation to the previous state of the subject; not a next-state rule.
    subject_value=state[names.index(subject)]
    extra=torch.tensor([[action=='drop',c==subject_value] for c in base.values(names,rooms)],dtype=torch.float32)
    return torch.cat((x,extra[None].expand(3,-1,-1)),dim=-1)


class DropTracker(base.EntityTracker):
    def __init__(self,update_hidden=32,readout_hidden=16):
        super().__init__(update_hidden,readout_hidden)
        self.update_net[0]=nn.Linear(15,update_hidden)

    def initialize_from(self,state):
        expanded={k:v.clone() for k,v in state.items()}
        expanded['update_net.0.weight']=torch.cat((state['update_net.0.weight'],torch.zeros(state['update_net.0.weight'].shape[0],2)),dim=1)
        self.load_state_dict(expanded)


@torch.inference_mode()
def predict_updates(model,names,rooms,previous,events):
    x=torch.stack([features(n,rooms,s,e) for n,s,e in zip(names,previous,events)])
    indices=model.update_logits(x).argmax(-1).tolist()
    states=[[base.values(n,rooms)[j] for j in row] for n,row in zip(names,indices)]
    rx=torch.stack([base.readout_features(n,rooms,s) for n,s in zip(names,states)])
    answers=[['unknown',*rooms][j] for j in model.answer_logits(rx).argmax(-1).tolist()]
    return states,answers


@torch.inference_mode()
def rollout(model,rows):
    model.eval();result={r['id']:[] for r in rows};previous={r['id']:['unknown']*3 for r in rows}
    for rooms in sorted({tuple(r['rooms']) for r in rows}):
        group=[r for r in rows if tuple(r['rooms'])==rooms]
        for step in range(max(len(r['story'].splitlines()) for r in group)):
            active=[r for r in group if step<len(r['story'].splitlines())]
            events=[r['story'].splitlines()[step] for r in active];priors=[previous[r['id']] for r in active]
            states,answers=predict_updates(model,[r['names'] for r in active],list(rooms),priors,events)
            for r,p,e,s,a in zip(active,priors,events,states,answers):
                result[r['id']].append(dict(previous=p,event=e,state=s,answer=a));previous[r['id']]=s
    return result


def local_table():
    """All reachable typed states and legal actions in this finite canonical world."""
    names=list(PEOPLE)+[OBJ];rows=[]
    for p0,p1 in itertools.product(['unknown',*ROOMS],repeat=2):
        for obj in ['unknown',*ROOMS,*PEOPLE]:
            state=[p0,p1,obj]
            if obj in PEOPLE and state[names.index(obj)]=='unknown':continue
            for event in [*[Event('move',p,r) for p in PEOPLE for r in ROOMS],
                          *[Event('place',OBJ,r) for r in ROOMS],
                          *[Event(a,p,OBJ) for a in ('pick_up','drop') for p in PEOPLE]]:
                w=World(PEOPLE,ROOMS,(OBJ,))
                w.person_rooms={p:r for p,r in zip(PEOPLE,state[:2]) if r!='unknown'}
                if obj in PEOPLE:w.holders[OBJ]=obj
                elif obj!='unknown':w.object_rooms[OBJ]=obj
                try:text=w.apply(event)
                except ValueError:continue
                after=[w.location(p) for p in PEOPLE]+[w.holders.get(OBJ,w.location(OBJ))]
                row=dict(names=names,rooms=list(ROOMS),previous=state,event=text,state=after,answer=w.location(OBJ),action=event.action)
                row['id']=config_digest(row);rows.append(row)
    return rows


def tensors(rows):
    x=[];y=[];rx=[];a=[]
    for r in rows:
        x.append(features(r['names'],r['rooms'],r['previous'],r['event']))
        y.append([base.values(r['names'],r['rooms']).index(v) for v in r['state']])
        rx.append(base.readout_features(r['names'],r['rooms'],r['state']))
        a.append(['unknown',*r['rooms']].index(r['answer']))
    return torch.stack(x),torch.tensor(y),torch.stack(rx),torch.tensor(a)


def build_stories(seed=20261007):
    from entity_stress import materialize,RENAME
    rows=[];rng=random.Random(seed)
    for length in (10,25,100):
        for mode in ('release_stays','other_repicks','repeated_cycles'):
            index=0;attempts=0
            while index<12:
                attempts+=1
                if attempts>1000:raise ValueError("Could not generate unique stories")
                p=rng.choice(PEOPLE);q=next(x for x in PEOPLE if x!=p);room=rng.choice(ROOMS)
                events=[Event('move',p,room),Event('move',q,room),Event('place',OBJ,room),Event('pick_up',p,OBJ)]
                if mode=='other_repicks':events += [Event('drop',p,OBJ),Event('pick_up',q,OBJ)]
                world=World(PEOPLE,ROOMS,(OBJ,))
                for e in events:world.apply(e)
                # Reserve four final events; keep the object held at the prefix end.
                while len(events)<length-4:
                    holder=world.holders.get(OBJ)
                    if holder is None:e=Event('pick_up',next(x for x in PEOPLE if world.location(x)==world.location(OBJ)),OBJ)
                    elif mode=='repeated_cycles' and len(events)<length-5 and rng.random()<.45:e=Event('drop',holder,OBJ)
                    else:e=Event('move',rng.choice(PEOPLE),rng.choice(ROOMS))
                    world.apply(e);events.append(e)
                holder=world.holders[OBJ];other=next(x for x in PEOPLE if x!=holder)
                start=rng.choice(ROOMS);end=rng.choice([x for x in ROOMS if x!=start])
                prefix=events+[Event('move',holder,start),Event('move',other,start)]
                group=[]
                for dropped in (True,False):
                    full=prefix+[Event('drop',holder,OBJ) if dropped else Event('move',other,start),Event('move',holder,end)]
                    for renamed in (False,True):
                        es=[Event(e.action,RENAME[e.subject],RENAME[e.target]) for e in full] if renamed else full
                        people=[RENAME[p] for p in PEOPLE] if renamed else PEOPLE
                        rooms=list(reversed([RENAME[r] for r in ROOMS])) if renamed else ROOMS
                        obj=RENAME[OBJ] if renamed else OBJ
                        row=materialize(es,people,rooms,obj)
                        row.update(length=length,mode=mode,vocabulary='renamed' if renamed else 'original',pair_id=f'{length}:{mode}:{index}:{renamed}',variant='drop' if dropped else 'keep')
                        row['id']=config_digest(dict(story=row['story'],names=row['names'],rooms=row['rooms']))
                        group.append(row)
                if not ({r["id"] for r in group} & {r["id"] for r in rows}):
                    rows.extend(group);index+=1
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate stories')
    return rows
