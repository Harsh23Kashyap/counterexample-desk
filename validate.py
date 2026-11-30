"""Reconstruct saved decisions and statistics without the study/metrics producer."""
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import numpy as np
import native_adapter

ROOT=Path(__file__).resolve().parent


def equal(a,b):
    return int(a in ('Yes','No') and b in ('Yes','No') and a==b)


def winners(model,candidates,kind):
    scores=[]
    for candidate in candidates:
        if kind=='original':
            scores.append(Fraction(sum(equal(p[0],m[0]) for p,m in zip(candidate,model)),len(model)))
        elif kind=='augmented':
            scores.append(Fraction(sum(equal(p[v],m[v]) for p,m in zip(candidate,model) for v in range(3)),len(model)*3))
        elif kind=='invariance':
            scores.append(Fraction(sum(equal(p[0],p[v]) for p in candidate for v in (1,2)),len(model)*2))
        else:raise ValueError(kind)
    return [i for i,value in enumerate(scores) if value==max(scores)],scores


def score_rows(model,candidates,selected,variants):
    return [float(Fraction(sum(equal(candidates[c][q][v],row[v]) for c in selected for v in variants),len(selected)*len(variants))) for q,row in enumerate(model)]


def validate_summary(cohort,model_by_id,programs,summary):
    differences=[];original_differences=[]
    for task in dict.fromkeys(case['task'] for case in cohort):
        cases=[case for case in cohort if case['task']==task]
        train=[case for case in cases if case['split']=='train']
        test=[case for case in cases if case['split']=='test']
        pool=[candidate for candidate in programs if candidate['task']==task]
        assert len(train)==len(test)==32 and len(pool)==6
        row=summary['tasks'][task]
        assert row['candidate_ids']==[candidate['call_id'] for candidate in pool]
        tm=[model_by_id[case['id']] for case in train];em=[model_by_id[case['id']] for case in test]
        tp=[[candidate['answers'][case['id']] for case in train] for candidate in pool]
        ep=[[candidate['answers'][case['id']] for case in test] for candidate in pool]
        assert row['model_valid']==sum(x in ('Yes','No') for values in em for x in values)
        assert row['model_total']==96
        assert row['model_correct']==sum(equal(values[v],case['target']) for values,case in zip(em,test) for v in range(3))
        independently={}
        for kind in ('original','augmented','invariance','constant'):
            if kind=='constant':
                training=[[[value]*3 for case in train] for value in ('Yes','No')]
                testing=[[[value]*3 for case in test] for value in ('Yes','No')]
            else:training,testing=tp,ep
            indices,scores=winners(tm,training,'augmented' if kind=='constant' else kind)
            saved=row['selectors'][kind]
            assert saved['selected']==indices
            assert saved['scores']==[{'numerator':v.numerator,'denominator':v.denominator} for v in scores]
            values=score_rows(em,testing,indices,(0,1,2))
            assert saved['test_question_scores']==values
            assert saved['strict_tracking']==float(np.mean(values))
            if kind!='constant':
                originals=score_rows(em,testing,indices,(0,))
                assert saved['test_original_scores']==originals
                assert saved['program_valid']==sum(testing[c][q][v] in ('Yes','No') for c in indices for q in range(32) for v in range(3))
                assert saved['program_total']==len(indices)*96
                assert saved['program_correct']==sum(equal(testing[c][q][v],test[q]['target']) for c in indices for q in range(32) for v in range(3))
                matches=sum(equal(testing[c][q][v],em[q][v]) for c in indices for q in range(32) for v in range(3))
                denominator=row['model_valid']*len(indices)
                assert saved['native_conditional_tracking']==(matches/denominator if denominator else None)
                states=Counter()
                for c in indices:
                    for q in range(32):
                        for v in (1,2):
                            quartet=[testing[c][q][0],testing[c][q][v],em[q][0],em[q][v]]
                            if any(x not in ('Yes','No') for x in quartet):state='invalid'
                            else:
                                p=quartet[0]!=quartet[1];m=quartet[2]!=quartet[3]
                                state={ (False,False):'both_stable',(False,True):'model_only',(True,False):'program_only',(True,True):'both_change'}[p,m]
                            states[state]+=1
                assert saved['stability_counts']==dict(states)
                independently[kind]=(values,originals)
        a,b=independently['augmented'],independently['original']
        differences.append([x-y for x,y in zip(a[0],b[0])])
        original_differences.append(float(np.mean(a[1])-np.mean(b[1])))
    rng=np.random.RandomState(1702);boot=np.zeros(10000)
    for values in differences:
        values=np.asarray(values)
        draws=rng.randint(0,32,size=(10000,32))
        boot+=np.mean(values[draws],axis=1)/2
    primary=summary['primary']
    mean=float(np.mean([np.mean(values) for values in differences])*100)
    bounds=[float(x*100) for x in np.percentile(boot,[2.5,97.5])]
    original=float(np.mean(original_differences)*100)
    assert primary['mean_pp']==mean and primary['ci95_pp']==bounds
    assert primary['original_input_difference_pp']==original
    assert primary['registered_improvement_met']==bool(mean>=3 and bounds[0]>0 and original>=0)
    return {'passed':True,'tasks':2,'held_out_questions':64,'generated_candidates':12,
            'bootstrap_draws':10000,'scope':'Independent selection/denominator/ties/coverage/correctness/stability/bootstrap reconstruction; program replay is separate.'}


def main():
    cohort=json.loads((ROOT/'data/cohort.json').read_text())
    study=json.loads((ROOT/'results/study.json').read_text())
    native=native_adapter.load()
    plan=json.loads((ROOT/'data/target-request-plan.json').read_text())
    model={case['id']:[None]*3 for case in cohort}
    code_plan=json.loads((ROOT/'results/code-request-plan.json').read_text())
    records={}
    for call in [*plan,*code_plan]:
        base=ROOT/'results/raw'/call['call_id']
        raw=Path(str(base)+'.response.bin').read_bytes()
        record=json.loads(Path(str(base)+'.json').read_text())
        assert record['request_sha256']==call['request_sha256']
        assert record['raw_sha256']==hashlib.sha256(raw).hexdigest() and record['raw_bytes']==len(raw)
        try:decoded=json.loads(raw)
        except (ValueError,UnicodeError):decoded={'message':{'content':''},'invalid_response_json':True}
        if not isinstance(decoded,dict):decoded={'message':{'content':''},'invalid_response_schema':True}
        if not isinstance(decoded.get('message'),dict) or not isinstance(decoded['message'].get('content'),str):
            decoded={**decoded,'message':{'content':''},'invalid_response_schema':True}
        assert record['response']==decoded
        records[call['call_id']]=decoded
        if call['call_id'].startswith('target'):
            model[call['case_id']][call['variant_index']]=native['match_answer_fuzzy'](native['extract_final_answer'](decoded['message']['content']),['Yes','No'])
    assert model==study['model_answers']
    assert [candidate['call_id'] for candidate in study['programs']]==[call['call_id'] for call in code_plan]
    for candidate in study['programs']:
        call=next(row for row in code_plan if row['call_id']==candidate['call_id'])
        assert candidate['task']==call['task']
        code=native['extract_code_explanation'](records[candidate['call_id']]['message']['content'])
        assert candidate['code']==code
        for case in cohort:
            if case['task']!=candidate['task']:continue
            outputs=candidate['execution'][case['id']]
            assert len(outputs)==3
            parsed=[native['match_answer_fuzzy'](native['extract_final_answer'](outcome['output'],default_full_text=True),['Yes','No']) if outcome['status']=='ok' else None for outcome in outputs]
            assert candidate['answers'][case['id']]==parsed
    report=validate_summary(cohort,model,study['programs'],study['summary'])
    report['raw_responses_verified']=len(records)
    destination=ROOT/'results/validation.json'
    with destination.open('x') as stream:json.dump(report,stream,indent=2);stream.write('\n')
    print('Independent validation passed')


if __name__=='__main__':main()
