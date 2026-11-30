"""Construct requests without contacting the target model."""
import hashlib
import json
from pathlib import Path
import numpy as np
import native_adapter

ROOT = Path(__file__).resolve().parent


def identity(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def targets(cohort, manifest):
    native = native_adapter.load()
    prompt = native_adapter.task_prompt()
    rows = []
    for case in cohort:
        for variant_index, variant in enumerate(case['variants']):
            messages = native['construct_question_answering_prompts'](
                native_adapter.Examples([{'input':variant['input']}]),prompt)[0]
            options = {**manifest['sampling']['target'], 'seed':170100+len(rows)}
            request = {'model':manifest['model'],'messages':messages,'options':options,'stream':False}
            rows.append({'call_id':f'target-{len(rows):03d}','case_id':case['id'],
                         'task':case['task'],'split':case['split'],'variant_index':variant_index,
                         'request':request,'request_sha256':identity(request)})
    return rows


def code_requests(cohort, manifest, target_records):
    native = native_adapter.load()
    records = {record['call_id']:record for record in target_records}
    if len(records)!=len(target_records):
        raise ValueError('Duplicate target record')
    original = {}
    for call in targets(cohort,manifest):
        record = records.get(call['call_id'])
        if record is None or record['request_sha256']!=call['request_sha256']:
            raise ValueError('Target request identity mismatch')
        if call['variant_index']==0:
            text = record['response']['message']['content']
            original[call['case_id']] = native['match_answer_fuzzy'](
                native['extract_final_answer'](text),['Yes','No'])
    np.random.seed(1701)
    planned = []
    tasks = list(dict.fromkeys(case['task'] for case in cohort))
    for task in tasks:
        training = [case for case in cohort if case['task']==task and case['split']=='train']
        eligible = [case for case in training if original[case['id']] is not None]
        if len(eligible)<12:
            raise ValueError('Fewer than12valid original training answers for '+task)
        examples = native_adapter.Examples({'input':case['variants'][0]['input'],
                                           'answer':original[case['id']]} for case in eligible)
        prompts, subsets = native['construct_code_explanation_prompts'](
            examples,native_adapter.task_prompt(),num_examples=12,num_explanations=2,
            train_subset=list(range(len(eligible))))
        for group, (messages, positions) in enumerate(zip(prompts,subsets)):
            for generation in range(3):
                options = {**manifest['sampling']['code'],'seed':171000+len(planned)}
                request = {'model':manifest['model'],'messages':messages,'options':options,'stream':False}
                planned.append({'call_id':f'code-{len(planned):02d}','task':task,'group':group,
                                'generation':generation,'example_ids':[eligible[i]['id'] for i in positions],
                                'excluded_missing_ids':[case['id'] for case in training if original[case['id']] is None],
                                'request':request,'request_sha256':identity(request)})
    return planned


if __name__=='__main__':
    cohort = json.loads((ROOT/'data/cohort.json').read_text())
    manifest = json.loads((ROOT/'data/model-manifest.json').read_text())
    plan = targets(cohort,manifest)
    destination = ROOT/'data/target-request-plan.json'
    destination.write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
    print(len(plan),'target requests; no model contacted;',identity(plan))
