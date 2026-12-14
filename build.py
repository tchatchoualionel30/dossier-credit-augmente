"""Assembler une page statique. Aucune inférence ni écriture de session en ligne."""
import json
from credit.engine import ROOT, CASES, SECTOR, read, metrics, controls, documents
from credit.workflow import PROMPT_ID, workflow, ask
from generate import fingerprint, QUERIES


def payload():
    records=read('results/generation.json')
    data=[]
    for cid,c in CASES.items():
        docs=documents(cid)
        traces=[r for r in records if r['case_id']==cid]
        assert [r['query'] for r in traces]==[q for _,q in QUERIES]
        for r in traces:
            assert r['sha256']==fingerprint(cid) and r['prompt_id']==PROMPT_ID
            replay=ask(workflow(lambda prompt:r['raw']),cid,r['query'])
            for key, value in replay.items():
                assert r[key]==value,(cid,r['source'],key)
        data.append(dict(**c,sectorName=SECTOR[c['sector']],metrics=metrics(c),checks=controls(c),
                         docs=docs,traces=traces))
    return dict(cases=data, evaluation=read('results/retrieval.json'))


def build(path, data):
    text=(ROOT/'ui/shell.html').read_text(encoding='utf-8')
    for key,file in [('STYLE','style.css'),('SCRIPT','main.js')]:
        text=text.replace('/*'+key+'*/',(ROOT/'ui'/file).read_text(encoding='utf-8'))
    text=text.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    path.write_text(text,encoding='utf-8')
    print(path, path.stat().st_size)


if __name__=='__main__':
    build(ROOT/'docs/index.html',payload())
