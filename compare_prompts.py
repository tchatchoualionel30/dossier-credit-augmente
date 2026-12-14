"""Comparer les réponses enregistrées des trois itérations avec un filtre identique."""
import hashlib
from collections import Counter
from credit.engine import read, documents
from credit.workflow import TEMPLATE, verify
from generate import fingerprint


def compare():
    reference=[x for x in read('results/generation.json') if x['raw']]
    expected=[(x['case_id'],x['query'],x['source']) for x in reference]
    variants=[read('results/essai-1.json'),read('results/essai-2.json'),
              dict(version=3,template=TEMPLATE,samples=reference)]
    for variant in variants:
        traces=variant['samples']
        digest=hashlib.sha256(variant['template'].encode()).hexdigest()[:12]
        assert [(x['case_id'],x['query'],x['source']) for x in traces]==expected
        good=[]
        reasons=Counter()
        for row in traces:
            assert row['prompt_id']==digest and row['sha256']==fingerprint(row['case_id'])
            ans=verify(dict(row,docs=documents(row['case_id'])))['answer']
            if ans['mode']=='llm':
                good.append(ans['question'])
            else:
                reasons[ans['reason']]+=1
        yield dict(version=variant['version'], n=len(traces), accepted=len(good),
                   distinct=len(set(good)), rejected=dict(reasons))


if __name__=='__main__':
    for record in compare():
        print(record)
