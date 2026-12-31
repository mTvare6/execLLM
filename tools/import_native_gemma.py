"""Import validated native-CPU Gemma results, preserving the portable baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

p=argparse.ArgumentParser();p.add_argument('campaign',type=Path);args=p.parse_args()
r=args.campaign.resolve();root=Path(__file__).resolve().parents[1]
summary=json.loads((r/'gemma-summary.json').read_text())
assert summary['llama_cpu_build']=='native AVX-VNNI'
assert summary['timed_requests']==24 and summary['warmups']==8
destination=root/'data/2026-12-31/gemma-school'
portable=destination.with_name('gemma-school-portable')
if not portable.exists():shutil.copytree(destination,portable)
for name in ['GEMMA_REPORT.md','gemma-summary.json','gemma-runs.csv','gemma-school-raw.tgz',
             'gemma-fp32-reference.json','gemma-downloads.json','gemma_reference.py',
             'analyze_gemma.py','gemma_measure.py','make_gemma_prompts.py']:
    shutil.copy2(r/name,destination/name)
for name in ['native-build-details.json','gemma-build-input-hashes.txt','gemma-input-identities.json']:
    shutil.copy2(r/'gemma-school'/name,destination/name)
rows=[dict(label=v['precision'].upper(),prompt=v['prompt_tokens'],
    prefill=[round(x,2) for x in v['prefill']],decode=[round(x,2) for x in v['decode']])
    for v in summary['comparisons']]
path=root/'app.js';script=path.read_text()
start=script.index('    rows: [');end=script.index('\n  ryzen:',start)
script=script[:start]+'    rows: '+json.dumps(rows,indent=2)+',\n  },'+script[end:]
old='School portable-build baseline · 31 Dec 2026. A native-CPU comparison is running; this recorded baseline is retained separately. Generation counts 63 decode updates.'
new='School native-CPU comparison · 31 Dec 2026. AVX-VNNI enabled in llama.cpp. Generation counts 63 decode updates in both engines.'
assert old in script or new in script
path.write_text(script.replace(old,new))
path=root/'index.html';html=path.read_text()
html=html.replace('School · i7-13700 (portable build)','School · i7-13700 (native CPU)')
html=html.replace('School portable-build baseline · 31 Dec 2026. Native-CPU remeasurement is in progress. Generation counts 63 decode updates.',new)
html=html.replace('app.js?v=school-native-pending-20261231','app.js?v=school-native-final-20261231')
path.write_text(html)
path=root/'sources/engine-comparison-20261231.html'
html=path.read_text().replace(
    'The site currently shows the measured portable-build school baseline. A remeasurement using native CPU instructions (including AVX-VNNI) is underway; the portable measurements will remain separately identifiable.',
    'The school comparison uses native CPU instructions, including verified AVX-VNNI in llama.cpp. The earlier portable-build baseline is retained separately and is not pooled with these results.')
path.write_text(html)
path=root/'evidence.txt';records=[]
for line in path.read_text().splitlines():
    value=json.loads(line)
    if value.get('id')=='gemma-school-20261231':
        value.update(status='Measured with native AVX-VNNI llama.cpp CPU build',
            comparisons=summary['comparisons'],cpu_build=summary['llama_cpu_build'])
    records.append(json.dumps(value,ensure_ascii=False))
path.write_text('\n'.join(records)+'\n')
checks=[hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name
        for f in sorted(destination.iterdir()) if f.is_file() and f.name!='SHA256SUMS']
(destination/'SHA256SUMS').write_text('\n'.join(checks)+'\n')
print(json.dumps(dict(imported=True,rows=rows),indent=2))
