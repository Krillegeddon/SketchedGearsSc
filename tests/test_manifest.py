"""Keep every command drawable by SolidCraft's native form renderer.
The host accepts more JSON Schema than the interactive dialog can draw.
"""
import json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class ManifestTests(unittest.TestCase):
    def test_native_forms(self):
        manifest=json.loads((ROOT/'sketched-gears-sc/plugin.json').read_text())
        self.assertLess((ROOT/'sketched-gears-sc/plugin.json').stat().st_size,16*1024)
        common={'type','title','description','default','unit','x-solidcraft-section'}
        extra={'string':{'minLength','maxLength','enum'},'number':{'minimum','maximum'},'array':{'maxItems','minItems','x-solidcraft-selection'}}
        for entry in manifest['runtime']['entries']:
            schema=entry['input_schema']
            for key,prop in schema['properties'].items():
                with self.subTest(entry=entry['name'],field=key):
                    self.assertIsInstance(prop['type'],str)
                    allowed = common|extra[prop['type']]
                    if prop['type']=='array':
                        # SolidCraft selection_field has its own keyword allowlist.
                        # Unlike scalar fields, it rejects `default`, even [].
                        allowed = allowed-{'default','unit'}
                    self.assertTrue(set(prop)<=allowed,set(prop)-allowed)
                    if prop['type']=='string' and 'default' in prop:self.assertIsInstance(prop['default'],str)
    def test_selection_fields_have_no_default(self):
        # Regression for the desktop's "agent or CLI" fallback. Empty selections
        # are initialized by the host, not by a JSON Schema default.
        manifest=json.loads((ROOT/'sketched-gears-sc/plugin.json').read_text())
        selections=[(e['name'],k,p) for e in manifest['runtime']['entries']
                    for k,p in e['input_schema']['properties'].items()
                    if p['type']=='array']
        self.assertEqual(len(selections),9)
        for entry,key,prop in selections:
            with self.subTest(entry=entry,field=key):
                self.assertNotIn('default',prop)
                self.assertEqual(prop['x-solidcraft-selection']['version'],1)
    def test_placement_is_required_and_only_uses_active_sketch_references(self):
        manifest=json.loads((ROOT/'sketched-gears-sc/plugin.json').read_text())
        for entry in manifest['runtime']['entries']:
            kind=entry['name']
            if kind in ('edit','objects'):continue
            schema=entry['input_schema'];props=schema['properties']
            keys=['pitch_line','start','back'] if kind=='rack' else ['line'] if kind=='length' else ['center']
            with self.subTest(entry=kind):
                self.assertEqual(schema['required'],keys)
                self.assertFalse(set(props)&{'sketch','plane','center_x','center_y','angle','height'})
                self.assertTrue(entry['dialog_hook'])
                for key in keys:
                    self.assertEqual(props[key]['minItems'],1)
                    self.assertEqual(props[key]['maxItems'],1)
        self.assertNotIn('sketch.create',manifest['runtime']['commands'])
        self.assertNotIn('sketch.finish',manifest['runtime']['commands'])
        entries={e['name']:e for e in manifest['runtime']['entries']}
        self.assertEqual(entries['length']['input_schema']['title'],'Length Constraint')
        self.assertEqual(entries['length']['input_schema']['properties']['adjustment']['default'],'0 mm')
        self.assertEqual(entries['pulley']['input_schema']['title'],'Timing Pulley')
        self.assertEqual(entries['edit']['input_schema']['title'],'Edit Object')
        self.assertEqual(list(entries).index('length'),list(entries).index('belt')+1)
        self.assertNotIn('ribbon_groups',manifest['runtime'])
        for entry in entries.values():
            self.assertFalse(entry['model_group'])
            slots=entry.get('slots',[])
            self.assertEqual([s['name'] for s in slots],[] if entry['name']=='objects' else ['Sketch'])
    def test_no_user_name_fields(self):
        manifest=json.loads((ROOT/'sketched-gears-sc/plugin.json').read_text())
        for entry in manifest['runtime']['entries']:
            with self.subTest(entry=entry['name']):
                self.assertNotIn('name',entry['input_schema']['properties'])
        editor=next(e for e in manifest['runtime']['entries'] if e['name']=='edit')
        self.assertEqual(editor['input_schema']['required'],['object'])
    def test_no_external_permissions(self):
        m=json.loads((ROOT/'sketched-gears-sc/plugin.json').read_text())
        self.assertNotIn('permissions',m['runtime'])
        self.assertNotIn('parameters.add',m['runtime']['commands'])
        self.assertEqual(len(m['runtime']['entries']),8)
    def test_all_entries_have_host_case(self):
        m=json.loads((ROOT/'sketched-gears-sc/plugin.json').read_text())
        cases=[json.loads(p.read_text())['entry'] for p in (ROOT/'sketched-gears-sc/tests').glob('*.json')]
        self.assertEqual({e['name'] for e in m['runtime']['entries']},set(cases))
    def test_timing_forms_use_pitch_and_gears_keep_module(self):
        manifest=json.loads((ROOT/'sketched-gears-sc/plugin.json').read_text())
        for entry in manifest['runtime']['entries']:
            props=entry['input_schema']['properties']
            if entry['name'] in ('belt','pulley','length'):
                self.assertNotIn('module',props)
                self.assertEqual(props['pitch']['title'],'Pitch')
                self.assertEqual(props['pitch']['default'],'5 mm')
            elif entry['name'] in ('gear','rack','internal'):
                self.assertIn('module',props)
                self.assertNotIn('pitch',props)

if __name__=='__main__':unittest.main()
