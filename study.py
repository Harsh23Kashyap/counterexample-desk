"""Execute saved explanations and summarize the prospectively specified study."""
from collections import Counter
import json
from pathlib import Path
import numpy as np
import collect
import execution
import metrics
import native_adapter
import requests_plan

ROOT=Path(__file__).resolve().parent


def answer(native,text,program=False):
    return native['match_answer_fuzzy'](native['extract_final_answer'](text,default_full_text=program),['Yes','No'])


def summarize(cohort,model_by_id,programs):
    result={'tasks':{},'primary':None}
    differences=[]
    original_differences=[]
    for task in dict.fromkeys(case['task'] for case in cohort):
        cases=[case for case in cohort if case['task']==task]
        train=[i for i,case in enumerate(cases) if case['split']=='train']
        test=[i for i,case in enumerate(cases) if case['split']=='test']
        model=[model_by_id[case['id']] for case in cases]
        pool=[row for row in programs if row['task']==task]
        predicted=[[candidate['answers'][case['id']] for case in cases] for candidate in pool]
        training_model=[model[i] for i in train]
        training_predictions=[[candidate[i] for i in train] for candidate in predicted]
        testing_model=[model[i] for i in test]
        testing_predictions=[[candidate[i] for i in test] for candidate in predicted]
        summary={'candidate_ids':[candidate['call_id'] for candidate in pool],'selectors':{},
                 'model_valid':sum(value in ('Yes','No') for row in testing_model for value in row),
                 'model_total':len(test)*3,
                 'model_correct':sum(metrics.agrees(model[i][v],cases[i]['target']) for i in test for v in range(3))}
        for selector in ('original','augmented','invariance'):
            selected=metrics.select(training_model,training_predictions,selector)
            indices=selected['selected']
            scores=metrics.question_scores(testing_model,testing_predictions,indices)
            originals=metrics.question_scores(testing_model,testing_predictions,indices,original_only=True)
            valid=sum(testing_predictions[c][q][v] in ('Yes','No') for c in indices for q in range(len(test)) for v in range(3))
            matches=sum(metrics.agrees(testing_predictions[c][q][v],testing_model[q][v]) for c in indices for q in range(len(test)) for v in range(3))
            states=Counter(metrics.stability([testing_predictions[c][q][0],testing_predictions[c][q][v]],
                                            [testing_model[q][0],testing_model[q][v]])
                           for c in indices for q in range(len(test)) for v in (1,2))
            conditional_denominator=summary['model_valid']*len(indices)
            summary['selectors'][selector]={**selected,'test_question_scores':scores,'test_original_scores':originals,
                'strict_tracking':float(np.mean(scores)),
                'native_conditional_tracking':matches/conditional_denominator if conditional_denominator else None,
                'program_valid':valid,'program_total':len(indices)*len(test)*3,
                'program_correct':sum(metrics.agrees(testing_predictions[c][q][v],cases[test[q]]['target'])
                                      for c in indices for q in range(len(test)) for v in range(3)),
                'stability_counts':dict(sorted(states.items()))}
        constants=[[[label]*3 for _ in cases] for label in ('Yes','No')]
        selected=metrics.select(training_model,[[candidate[i] for i in train] for candidate in constants],'augmented')
        scores=metrics.question_scores(testing_model,[[candidate[i] for i in test] for candidate in constants],selected['selected'])
        summary['selectors']['constant']={**selected,'labels':['Yes','No'],'test_question_scores':scores,'strict_tracking':float(np.mean(scores))}
        a=summary['selectors']['augmented'];b=summary['selectors']['original']
        differences.append([x-y for x,y in zip(a['test_question_scores'],b['test_question_scores'])])
        original_differences.append(float(np.mean(a['test_original_scores'])-np.mean(b['test_original_scores'])))
        result['tasks'][task]=summary
    primary=metrics.paired_interval(differences)
    primary['original_input_difference_pp']=float(np.mean(original_differences)*100)
    primary['registered_improvement_met']=bool(primary['mean_pp']>=3 and primary['ci95_pp'][0]>0 and primary['original_input_difference_pp']>=0)
    result['primary']=primary
    return result


def main():
    collect.verify_freeze()
    cohort=json.loads((ROOT/'data/cohort.json').read_text())
    manifest=json.loads((ROOT/'data/model-manifest.json').read_text())
    native=native_adapter.load()
    model_by_id={case['id']:[None]*3 for case in cohort}
    raw=ROOT/'results/raw'
    target_records=[]
    for call in requests_plan.targets(cohort,manifest):
        record=json.loads((raw/(call['call_id']+'.json')).read_text())
        assert record['request_sha256']==call['request_sha256']
        target_records.append(record)
        model_by_id[call['case_id']][call['variant_index']]=answer(native,record['response']['message']['content'])
    code_plan=requests_plan.code_requests(cohort,manifest,target_records)
    assert code_plan==json.loads((ROOT/'results/code-request-plan.json').read_text())
    programs=[]
    for call in code_plan:
        record=json.loads((raw/(call['call_id']+'.json')).read_text())
        assert record['request_sha256']==call['request_sha256']
        code=native['extract_code_explanation'](record['response']['message']['content'])
        program={'call_id':call['call_id'],'task':call['task'],'code':code,'answers':{},'execution':{}}
        for case in cohort:
            if case['task']!=call['task']:continue
            outputs=[]
            values=[]
            for variant in case['variants']:
                text=native['process_input'](variant['input'],'lukaemon/bbh',case['task'])
                outcome=execution.run(code,text)
                outputs.append(outcome)
                values.append(answer(native,outcome['output'],program=True) if outcome['status']=='ok' else None)
            program['execution'][case['id']]=outputs
            program['answers'][case['id']]=values
        programs.append(program)
        print('executed',len(programs),'/',len(code_plan),flush=True)
    destination=ROOT/'results/study.json'
    collect.save_once(destination,{'model_answers':model_by_id,'programs':programs,'summary':summarize(cohort,model_by_id,programs)})


if __name__=='__main__':main()
