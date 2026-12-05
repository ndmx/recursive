import unittest
from lessons.mini_world import Event, World, worked_example


class MiniWorldTests(unittest.TestCase):
    def ready(self):
        world = World()
        world.apply(Event('move', 'Maya', 'kitchen'))
        world.apply(Event('place', 'key', 'kitchen'))
        return world

    def test_unknown_is_not_an_invented_room(self):
        world = World()
        self.assertEqual(world.location('key'), 'unknown')
        self.assertEqual(world.location('Maya'), 'unknown')
        with self.assertRaises(ValueError):
            world.location('missing')

    def test_carried_object_moves_with_person(self):
        world = self.ready()
        world.apply(Event('pick_up', 'Maya', 'key'))
        world.apply(Event('move', 'Maya', 'garden'))
        self.assertEqual(world.location('key'), 'garden')
        self.assertNotIn('key', world.object_rooms)

    def test_dropped_object_stays_behind(self):
        world = self.ready()
        world.apply(Event('pick_up', 'Maya', 'key'))
        world.apply(Event('drop', 'Maya', 'key'))
        world.apply(Event('move', 'Maya', 'hall'))
        self.assertEqual(world.location('key'), 'kitchen')

    def test_invalid_actions_leave_state_unchanged(self):
        world = self.ready()
        for event in [Event('pick_up', 'Leo', 'key'), Event('drop', 'Maya', 'key'),
                      Event('place', 'key', 'garden'), Event('move', 'Maya', 'moon'),
                      Event('fly', 'Maya', 'hall')]:
            before = world.snapshot()
            with self.assertRaises(ValueError):
                world.apply(event)
            self.assertEqual(world.snapshot(), before)

    def test_two_unknown_locations_do_not_allow_pickup(self):
        with self.assertRaises(ValueError):
            World().apply(Event('pick_up', 'Maya', 'key'))

    def test_another_person_cannot_take_or_drop_carried_object(self):
        world = self.ready()
        world.apply(Event('move', 'Leo', 'kitchen'))
        world.apply(Event('pick_up', 'Maya', 'key'))
        for action in ('pick_up', 'drop'):
            with self.assertRaises(ValueError):
                world.apply(Event(action, 'Leo', 'key'))
        world.apply(Event('drop', 'Maya', 'key'))
        world.apply(Event('pick_up', 'Leo', 'key'))
        world.apply(Event('move', 'Leo', 'hall'))
        self.assertEqual(world.location('key'), 'hall')

    def test_trace_snapshots_are_independent(self):
        example = worked_example()
        self.assertEqual(example['trace'][2]['state']['locations']['key'], 'kitchen')
        self.assertEqual(example['trace'][3]['state']['locations']['key'], 'garden')
        self.assertEqual(example['trace'][-1]['state']['locations']['Maya'], 'hall')
        self.assertEqual([q['answer'] for q in example['questions']], ['garden', 'unknown'])

    def test_ambiguous_names_rejected(self):
        with self.assertRaises(ValueError):
            World(people=('key',))


if __name__ == '__main__':
    unittest.main()
