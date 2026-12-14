"""Vérification hors ligne des résultats archivés dans le dépôt."""
from build import build, payload
from credit.engine import ROOT, read
from compare_prompts import compare
from generate import QUERIES
import json


def test_rejeu_documents_et_questions():
    cases=payload()['cases']
    assert len(cases)==4
    for case in cases:
        assert len(case['docs'])==9
        assert len(case['traces'])==5
        for trace,(expected,query) in zip(case['traces'],QUERIES):
            assert trace['source']==('CL-'+case['sector'] if expected=='CL' else expected)
            if expected:
                assert trace['elapsed_ms']>0
                assert isinstance(json.loads(trace['raw']),dict)
            else:
                assert trace['raw'] is None and trace['mode']=='abstention'


def test_versions_du_prompt():
    runs=list(compare())
    assert [r['n'] for r in runs]==[16,16,16]
    assert [r['accepted'] for r in runs[:2]]==[6,7]
    assert runs[-1]['accepted']==sum(t['mode']=='llm' for t in read('results/generation.json'))


def test_page_synchronisee(tmp_path):
    output=tmp_path/'index.html'
    build(output,payload())
    assert output.read_text('utf-8')==(ROOT/'docs/index.html').read_text('utf-8')
