"""A small, deterministic world. No neural network or third-party dependencies."""
from dataclasses import dataclass, field
import json


@dataclass(frozen=True)
class Event:
    action: str
    subject: str
    target: str


@dataclass
class World:
    people: tuple[str, ...] = ('Maya', 'Leo')
    rooms: tuple[str, ...] = ('kitchen', 'garden', 'hall')
    objects: tuple[str, ...] = ('key', 'book')
    person_rooms: dict[str, str] = field(default_factory=dict, init=False)
    object_rooms: dict[str, str] = field(default_factory=dict, init=False)
    holders: dict[str, str] = field(default_factory=dict, init=False)

    def __post_init__(self):
        names = self.people + self.rooms + self.objects
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError('Names must be nonempty strings')
        if len(set(names)) != len(names):
            raise ValueError('People, rooms, and objects must have distinct names')

    def location(self, entity: str) -> str:
        """Resolve an object's location through its carrier, if it has one."""
        if entity in self.people:
            return self.person_rooms.get(entity, 'unknown')
        if entity in self.objects:
            carrier = self.holders.get(entity)
            if carrier is not None:
                return self.person_rooms.get(carrier, 'unknown')
            return self.object_rooms.get(entity, 'unknown')
        raise ValueError(f'Undeclared entity: {entity}')

    def apply(self, event: Event) -> str:
        """Validate before changing state; return the corresponding observation."""
        action, subject, target = event.action, event.subject, event.target
        if action == 'move':
            if subject not in self.people or target not in self.rooms:
                raise ValueError('move requires a declared person and room')
            self.person_rooms[subject] = target
            return f'{subject} moves to the {target}.'
        if action == 'place':
            if subject not in self.objects or target not in self.rooms:
                raise ValueError('place requires a declared object and room')
            if subject in self.object_rooms or subject in self.holders:
                raise ValueError('place only establishes an object for the first time')
            self.object_rooms[subject] = target
            return f'The {subject} is in the {target}.'
        if action == 'pick_up':
            if subject not in self.people or target not in self.objects:
                raise ValueError('pick_up requires a declared person and object')
            room = self.location(subject)
            if room == 'unknown' or target in self.holders or self.location(target) != room:
                raise ValueError('Picking up requires a loose object in the same known room')
            self.holders[target] = subject
            del self.object_rooms[target]
            return f'{subject} picks up the {target}.'
        if action == 'drop':
            if subject not in self.people or target not in self.objects:
                raise ValueError('drop requires a declared person and object')
            if self.holders.get(target) != subject:
                raise ValueError('Only the carrier can drop an object')
            self.object_rooms[target] = self.person_rooms[subject]
            del self.holders[target]
            return f'{subject} drops the {target}.'
        raise ValueError(f'Unknown action: {action}')

    def snapshot(self) -> dict:
        """Return independent copies, so saved history cannot change later."""
        return {
            'people': dict(self.person_rooms),
            'loose_objects': dict(self.object_rooms),
            'carried_by': dict(self.holders),
            'locations': {entity: self.location(entity) for entity in self.people + self.objects},
        }


def worked_example() -> dict:
    world = World()
    events = [
        Event('move', 'Maya', 'kitchen'),
        Event('place', 'key', 'kitchen'),
        Event('pick_up', 'Maya', 'key'),
        Event('move', 'Maya', 'garden'),
        Event('drop', 'Maya', 'key'),
        Event('move', 'Maya', 'hall'),
    ]
    trace = []
    for step, event in enumerate(events, 1):
        observation = world.apply(event)
        trace.append({'step': step, 'observation': observation, 'state': world.snapshot()})
    return {
        'kind': 'simulator_ground_truth_not_model_output',
        'trace': trace,
        'questions': [{'question': f'Where is the {obj}?', 'answer': world.location(obj)}
                      for obj in world.objects],
    }


if __name__ == '__main__':
    print(json.dumps(worked_example(), indent=2))
