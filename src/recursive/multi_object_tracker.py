"""Explicit object routing around a shared frozen one-object neural tracker.

The controller stores independent predicted memories; no simulator or gold labels
are used by inference. Routing is engineered, not learned multi-object attention.
"""
import re
import torch
import drop_tracker as single

PATTERNS=(('move',r'([A-Za-z]+) moves to the ([A-Za-z]+)\.'),
          ('place',r'The ([A-Za-z]+) is in the ([A-Za-z]+)\.'),
          ('pick_up',r'([A-Za-z]+) picks up the ([A-Za-z]+)\.'),
          ('drop',r'([A-Za-z]+) drops the ([A-Za-z]+)\.'))


def validate_schema(people,objects,rooms):
    if len(people)!=2 or not 1<=len(objects)<=4 or len(rooms)!=3:raise ValueError('Requires two people, one to four objects, three rooms')
    names=list(people)+list(objects)+list(rooms)
    if len(set(names))!=len(names) or 'unknown' in names or any(re.fullmatch('[A-Za-z]+',n) is None for n in names):
        raise ValueError('Distinct alphabetic names required; unknown is reserved')


def parse_event(text,people,objects,rooms):
    for action,pattern in PATTERNS:
        m=re.fullmatch(pattern,text)
        if not m:continue
        subject,target=m.groups()
        if action=='move' and subject in people and target in rooms:return action,subject,target
        if action=='place' and subject in objects and target in rooms:return action,subject,target
        if action in ('pick_up','drop') and subject in people and target in objects:return action,subject,target
    raise ValueError('Unsupported canonical event or undeclared reference')


@torch.inference_mode()
def rollout(model,rows):
    model.eval();out={r['id']:[] for r in rows};memories={};answers={}
    for r in rows:
        validate_schema(r['people'],r['objects'],r['rooms'])
        if not r['story'].splitlines():raise ValueError('Empty story')
        memories[r['id']]={o:['unknown']*3 for o in r['objects']}
        answers[r['id']]={o:'unknown' for o in r['objects']}
    if len(out)!=len(rows):raise ValueError('Duplicate story IDs')
    for rooms in sorted({tuple(r['rooms']) for r in rows}):
        group=[r for r in rows if tuple(r['rooms'])==rooms]
        lines={r['id']:r['story'].splitlines() for r in group}
        for step in range(max(map(len,lines.values()))):
            active=[r for r in group if step<len(lines[r['id']])]
            work=[];before={}
            for r in active:
                rid=r['id'];text=lines[rid][step]
                action,subject,target=parse_event(text,r['people'],r['objects'],r['rooms'])
                before[rid]={o:s.copy() for o,s in memories[rid].items()}
                selected=r['objects'] if action=='move' else [subject if action=='place' else target]
                for obj in selected:work.append((r,obj,text))
            states,locations=single.predict_updates(model,[r['people']+[o] for r,o,_ in work],list(rooms),
                        [memories[r['id']][o] for r,o,_ in work],[t for _,_,t in work])
            for (r,obj,_),state,answer in zip(work,states,locations):
                memories[r['id']][obj]=state;answers[r['id']][obj]=answer
            for r in active:
                rid=r['id'];m=memories[rid]
                if len({tuple(s[:2]) for s in m.values()})!=1:raise ValueError('Predicted person memories disagree')
                state=next(iter(m.values()))[:2]+[m[o][2] for o in r['objects']]
                prior=next(iter(before[rid].values()))[:2]+[before[rid][o][2] for o in r['objects']]
                out[rid].append(dict(previous=prior,event=lines[rid][step],state=state,answers=answers[rid].copy()))
    return out
