import importlib.util,json,tempfile
from pathlib import Path
request=json.load(__import__('sys').stdin);here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('study_checks',here/'check.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
parent=module.ROOT/'target/context-author-study-evidence';out=Path(tempfile.mkdtemp(prefix='formal-',dir=parent));out.rmdir();module.run(out)
r=json.loads((out/'results.json').read_text());details={k:r[k] for k in ['models','model_defects','proof_modules','proof_defects','python_policy_defects','spec_challenge']};details['logs']=str(out.relative_to(module.ROOT))
print(json.dumps(dict(run=request['run'],status='pass',checks=['policy_models','policy_proofs','fault_controls'],details=details)))
