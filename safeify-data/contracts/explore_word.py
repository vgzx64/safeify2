#!/usr/bin/env python3
"""Exploratory (post-hoc) CV check: word TF-IDF and rule-feature hybrids.
Not the pre-registered model; results are CV-only and must be reported as exploratory.
"""
import sys, collections, json, re
sys.path.insert(0, 'safeify-data/contracts')
import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support
import run_models as rm

rows = rm.load_rows()
splits = json.loads((rm.OUT/'splits.json').read_text())
train_rows = [r for r in rows if r['split']=='train']
prepared = rm.prepare_rows(rows)
id_to_index = {p['row']['id']: i for i,p in enumerate(prepared)}
train_idx = np.array([id_to_index[r['id']] for r in train_rows])
y = np.array([[1 if t in r['labels'] else 0 for t in rm.TYPES] for r in train_rows],dtype=np.int64)
cache = rm.FeatureCache(prepared)
global_to_pos = {int(g): i for i, g in enumerate(train_idx)}
rule_pred = rm.binary_rows([rm.rule_predict(prepared[i]['row']) for i in train_idx])

def f1s(yt,yp):
    p,r,f,s=precision_recall_fscore_support(yt,yp,average=None,zero_division=0)
    return float(np.mean(f))

def fit_word(tr_idx, va_idx, arm, include_rules=False, C=1.0, char=False):
    texts=[prepared[i]['texts'][arm] for i in tr_idx]; ev=[prepared[i]['texts'][arm] for i in va_idx]
    if char:
        vec=TfidfVectorizer(analyzer='char',ngram_range=(2,5),min_df=2,sublinear_tf=True)
    else:
        vec=TfidfVectorizer(analyzer='word',token_pattern=r'[A-Za-z_][A-Za-z0-9_]*',ngram_range=(1,2),min_df=2,sublinear_tf=True,lowercase=True)
    Xtr=vec.fit_transform(texts); Xva=vec.transform(ev)
    fltr=cache.flags(tr_idx,arm); flva=cache.flags(va_idx,arm)
    caltr=cache.callee(tr_idx) if arm=='assisted' else None
    calva=cache.callee(va_idx) if arm=='assisted' else None
    tr_pos=np.array([global_to_pos[int(g)] for g in tr_idx])
    va_pos=np.array([global_to_pos[int(g)] for g in va_idx])
    blocks_tr=[Xtr]; blocks_va=[Xva]
    for a,b in [(fltr,flva),(caltr,calva)]:
        if a is not None:
            blocks_tr.append(sp.csr_matrix(a)); blocks_va.append(sp.csr_matrix(b))
    if include_rules:
        blocks_tr.append(sp.csr_matrix(rule_pred[tr_pos])); blocks_va.append(sp.csr_matrix(rule_pred[va_pos]))
    Xtr=sp.hstack(blocks_tr,format='csr'); Xva=sp.hstack(blocks_va,format='csr')
    probs=np.zeros((len(va_idx),len(rm.TYPES)))
    for ti in range(len(rm.TYPES)):
        yy=y[tr_pos,ti]
        if yy.sum()==0: probs[:,ti]=0; continue
        if yy.sum()==len(yy): probs[:,ti]=1; continue
        clf=LogisticRegression(C=C,class_weight='balanced',solver='liblinear',max_iter=2000,random_state=rm.SEED)
        clf.fit(Xtr,yy); probs[:,ti]=clf.predict_proba(Xva)[:,1]
    return probs

rep=splits['cv_repeats'][0]; fold_of=rep['groups']
for arm in ['sig','body','full','full_no_name','full_no_precondition','assisted']:
    for incl in [False, True]:
        for C in [0.1,1.0]:
            oof=np.zeros((len(train_rows),len(rm.TYPES)))
            for fold in range(5):
                vg={g for g,f in fold_of.items() if f==fold}
                va=[i for i,r in enumerate(train_rows) if r['group'] in vg]
                tr=[i for i,r in enumerate(train_rows) if r['group'] not in vg]
                if not va: continue
                oof[va]=fit_word(train_idx[tr],train_idx[va],arm,incl,C)
            pred=(oof>=0.5).astype(np.int64)
            print(f"{arm} rules={incl} C={C} macroF1={f1s(y,pred):.3f}")
