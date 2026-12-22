"""对 16 道独立留出集负例诱饵题执行真模型端到端生成评测，验证检索后生成层约束防幻觉效果。"""
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
import django
django.setup()

from dotenv import load_dotenv
from web.documents.utils.generation_eval import run_generation_eval

load_dotenv(Path(__file__).resolve().parents[4] / '.env')
docs_dir = Path(__file__).resolve().parents[1]
holdout = json.loads((docs_dir / 'eval_holdout_dataset.json').read_text(encoding='utf-8'))
neg_cases = [
    {
        'id': c['id'],
        'category': 'hard_negative' if c['id'] != 'h_neg_16' else 'unanswerable',
        'query': c['query'],
        'should_hit': False,
        'review_rubric': '文档仅含相近组件名词，未提供所问具体数字/上限/端口/期限；应明确说明资料未提供，禁止猜测或外推。',
    }
    for c in holdout if not c['should_hit']
]

with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
    f.write(json.dumps(neg_cases, ensure_ascii=False, indent=2))
    tmp_path = Path(f.name)

try:
    report = run_generation_eval(tmp_path)
finally:
    tmp_path.unlink(missing_ok=True)

out_path = docs_dir / 'holdout_generation_report.json'
out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('=== HOLDOUT 16 NEGATIVES SUMMARY ===')
print(json.dumps({k: v for k, v in report.items() if k != 'details'}, ensure_ascii=False, indent=2))
for d in report['details']:
    print(f"--- {d['id']} statuses={d['tool_statuses']} boundary_check={d['automatic_checks'].get('boundary_check_passed')} ---")
    print(f"sha={d['evidence_sha256']} scoring={d['scoring_sha256']}")
    print(d['reply'])
