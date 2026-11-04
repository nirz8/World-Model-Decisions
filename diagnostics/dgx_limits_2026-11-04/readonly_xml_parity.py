"""Compare constructed MJCF with upstream using the same writable test asset copy."""
import importlib.util,json,shutil,tempfile
from pathlib import Path
from robocasa.models.objects.objects import MJCFObject
spec=importlib.util.spec_from_file_location('wmd_original_object','/workspace/original_objects.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
source=Path('/opt/robocasa/robocasa/models/assets/objects/objaverse/bagel/bagel_7')
with tempfile.TemporaryDirectory(prefix='wmd-xml-parity-') as d:
 target=Path(d)/'bagel';shutil.copytree(source,target)
 paths=list(target.glob('*.xml'));assert len(paths)==1
 before=sorted(str(p.relative_to(target)) for p in target.rglob('*'))
 kwargs=dict(name='parity',mjcf_path=str(paths[0]),scale=(.8,1.,1.2))
 original=module.MJCFObject(**kwargs);modified=MJCFObject(**kwargs)
 assert original.get_xml()==modified.get_xml(),'Constructed XML differs'
 assert before==sorted(str(p.relative_to(target)) for p in target.rglob('*'))
report={'passed':True,'scope':'exact constructed MJCF for fixed bagel object and nonuniform scale; full kitchen still requires qualification'}
Path('/outputs/readonly-xml-parity.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
