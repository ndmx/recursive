"""Typed entity memory with learned, shared candidate scores and learned readout.

Fixed two-person/one-object pilot. No simulator is used by inference functions.
"""
import re
import torch
from torch import nn
from tracking_trace import columns
from tracking_transition import transitions, target_text, evaluate_rollout, evaluate_single

ACTIONS=('move','place','pick_up')
FEATURES=13


def parse_event(text,names,rooms):
    patterns=[('move',r'([A-Za-z]+) moves to the ([A-Za-z]+)\.'),
              ('place',r'The ([A-Za-z]+) is in the ([A-Za-z]+)\.'),
              ('pick_up',r'([A-Za-z]+) picks up the ([A-Za-z]+)\.')]
    for action,pattern in patterns:
        m=re.fullmatch(pattern,text)
        if m:
            subject,target=m.groups()
            if action=='move' and subject in names[:2] and target in rooms:return action,subject,target
            if action=='place' and subject==names[2] and target in rooms:return action,subject,target
            if action=='pick_up' and subject in names[:2] and target==names[2]:return action,subject,target
    raise ValueError('Unsupported event or undeclared reference')


def values(names,rooms):return ['unknown',*rooms,*names[:2]]


def update_features(names,rooms,state,event):
    """Equality/type relations only; no identity embeddings or next-state rules."""
    action,subject,target=parse_event(event,names,rooms)
    candidates=values(names,rooms)
    if len(names)!=3 or len(rooms)!=3 or len(state)!=3:raise ValueError('Requires two people, one object, three rooms')
    if any(v not in candidates for v in state) or any(v in names[:2] for v in state[:2]):raise ValueError('Invalid typed state')
    rows=[]
    for i,node in enumerate(names):
        row=[]
        for candidate in candidates:
            row.append([i<2,i==2,candidate=='unknown',candidate in rooms,candidate in names[:2],
                        *[action==a for a in ACTIONS],node==subject,node==target,
                        candidate==subject,candidate==target,candidate==state[i]])
        rows.append(row)
    return torch.tensor(rows,dtype=torch.float32)


def readout_features(names,rooms,state):
    """Local graph relations for each candidate room, pooled over entity slots.

A neural scorer must learn which node's location matters. No room is resolved here.
"""
    return torch.tensor([[[i==2,state[2]==node,state[i]==room] for i,node in enumerate(names)]
                         for room in ['unknown',*rooms]],dtype=torch.float32)


class EntityTracker(nn.Module):
    def __init__(self,update_hidden=32,readout_hidden=16):
        super().__init__()
        self.update_net=nn.Sequential(nn.Linear(FEATURES,update_hidden),nn.ReLU(),nn.Linear(update_hidden,1))
        self.readout_net=nn.Sequential(nn.Linear(3,readout_hidden),nn.ReLU(),nn.Linear(readout_hidden,1))
        mask=torch.zeros(3,6);mask[:2,4:]=float('-inf')
        self.register_buffer('type_mask',mask)

    def update_logits(self,x):return self.update_net(x).squeeze(-1)+self.type_mask
    def answer_logits(self,x):return self.readout_net(x).squeeze(-1).sum(-1)


def training_tensors(items,rooms):
    x=[];states=[];rx=[];answers=[]
    for t in items:
        names=t['columns'];candidates=values(names,rooms)
        x.append(update_features(names,rooms,t['previous'],t['event']))
        states.append([candidates.index(v) for v in t['state']])
        rx.append(readout_features(names,rooms,t['state']))
        answers.append(['unknown',*rooms].index(t['answer']))
    return torch.stack(x),torch.tensor(states),torch.stack(rx),torch.tensor(answers)


@torch.inference_mode()
def predict_updates(model,names,rooms,previous,events):
    x=torch.stack([update_features(n,rooms,s,e) for n,s,e in zip(names,previous,events)])
    indices=model.update_logits(x).argmax(-1).tolist()
    states=[[values(n,rooms)[i] for i in row] for n,row in zip(names,indices)]
    rx=torch.stack([readout_features(n,rooms,s) for n,s in zip(names,states)])
    answers=[['unknown',*rooms][i] for i in model.answer_logits(rx).argmax(-1).tolist()]
    return states,answers


@torch.inference_mode()
def rollout(model,rows,rooms):
    """Only observed story text and schema enter the model; carry own predictions."""
    model.eval();names=[columns(r) for r in rows]
    observations=[r['story'].splitlines() for r in rows]
    if any(len(e)!=5 for e in observations):raise ValueError('Five-event pilot only')
    previous=[['unknown']*3 for _ in rows];history={r['id']:[] for r in rows}
    for step in range(5):
        events=[e[step] for e in observations]
        states,answers=predict_updates(model,names,rooms,previous,events)
        for r,prior,event,state,answer in zip(rows,previous,events,states,answers):
            history[r['id']].append({'step':step+1,'previous':prior,'event':event,'generated':target_text(state,answer)})
        previous=states
    return history


@torch.inference_mode()
def single_predictions(model,items,rooms):
    states,answers=predict_updates(model,[t['columns'] for t in items],rooms,
                                   [t['previous'] for t in items],[t['event'] for t in items])
    return {t['id']:target_text(s,a) for t,s,a in zip(items,states,answers)}
