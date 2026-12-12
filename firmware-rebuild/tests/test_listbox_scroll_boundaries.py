"""Reject stale or ambiguous ListBox component receiver bindings."""
from pathlib import Path
import sys
import types
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from gui_listbox_scroll_boundaries import CONTRACTS, bindings, remap_receivers


def fixture(linked=True):
    factory = {name: old for old, name, _ in CONTRACTS}
    current = ({name: 0x2396000 + i * 16 for i, (_, name, _) in enumerate(CONTRACTS)}
               if linked else dict(factory))
    profile = {'functions': [{'name': name, 'start': hex(old),
                             'source': 'window_scroll_services.c'}
                            for old, name, _ in CONTRACTS]}
    module = ({'address': '0x2396000', 'bytes': 0x1000,
               'symbols': {name: hex(at) for name, at in current.items()}}
              if linked else None)
    guest = types.SimpleNamespace(listbox_inputs={'profile': profile, 'module': module})
    return guest, factory, current


class ScrollBoundaryTests(unittest.TestCase):
    def test_factory_receiver_addresses_remain_exact(self):
        guest, factory, current = fixture(False)
        rows = bindings(guest, factory, current)
        handlers = {old: object() for old, _, _ in CONTRACTS}
        self.assertEqual(remap_receivers(handlers, rows), handlers)

    def test_only_present_exact_contracts_move_to_C_symbols(self):
        guest, factory, current = fixture()
        rows = bindings(guest, factory, current)
        old, name, _ = CONTRACTS[2]
        receiver, unrelated = object(), object()
        handlers = {old: receiver, 0x203ffff: unrelated}
        moved = remap_receivers(handlers, rows)
        self.assertIs(moved[current[name]], receiver)
        self.assertNotIn(old, moved)
        self.assertIs(moved[0x203ffff], unrelated)
        self.assertEqual(handlers, {old: receiver, 0x203ffff: unrelated})

    def test_stale_linked_lookup_is_rejected(self):
        guest, factory, current = fixture()
        name = CONTRACTS[0][1]
        current[name] = factory[name]
        with self.assertRaisesRegex(ValueError, 'linked Scroll lookup'):
            bindings(guest, factory, current)

    def test_changed_factory_contract_is_rejected(self):
        guest, factory, current = fixture()
        guest.listbox_inputs['profile']['functions'][0]['start'] = '0x203001c'
        with self.assertRaisesRegex(ValueError, 'factory entry'):
            bindings(guest, factory, current)

    def test_wrong_source_or_missing_provider_is_rejected(self):
        guest, factory, current = fixture()
        guest.listbox_inputs['profile']['functions'][0]['source'] = 'other.c'
        with self.assertRaisesRegex(ValueError, 'provider source'):
            bindings(guest, factory, current)
        guest.listbox_inputs['profile']['functions'].pop(0)
        with self.assertRaisesRegex(ValueError, 'factory entry'):
            bindings(guest, factory, current)

    def test_receiver_collision_cannot_overwrite_unrelated_boundary(self):
        guest, factory, current = fixture()
        rows = bindings(guest, factory, current)
        old, name, _ = CONTRACTS[0]
        with self.assertRaisesRegex(ValueError, 'overwrite'):
            remap_receivers({old: object(), current[name]: object()}, rows)


if __name__ == '__main__':
    unittest.main()
