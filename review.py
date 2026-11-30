"""Export a saved discrepancy and verify it before local review or bounded replay."""
import argparse
import hashlib
import json
from pathlib import Path
import execution
import native_adapter

ROOT=Path(__file__).resolve().parent


def digest(body):
    return hashlib.sha256(body).hexdigest()


def state(program,model):
    if any(answer not in ('Yes','No') for answer in [*program,*model]):return 'invalid'
    return {(False,False):'both_stable',(False,True):'model_only',
            (True,False):'program_only',(True,True):'both_change'}[(program[0]!=program[1],model[0]!=model[1])]


def build(cohort,study,study_hash,case_id,candidate_id,variant_index):
    if type(variant_index) is not int or variant_index not in (1,2):
        raise ValueError('Choose registered variant1or2')
    case=next((row for row in cohort if row['id']==case_id),None)
    candidate=next((row for row in study['programs'] if row['call_id']==candidate_id),None)
    if case is None or candidate is None or candidate['task']!=case['task']:
        raise ValueError('Saved case/candidate identity mismatch')
    indices=(0,variant_index)
    model=[study['model_answers'][case_id][index] for index in indices]
    program=[candidate['answers'][case_id][index] for index in indices]
    return {'schema':'counterexample-desk-review-v1','study_sha256':study_hash,
            'case_id':case_id,'candidate_id':candidate_id,'variant_index':variant_index,
            'task':case['task'],'split':case['split'],'gold_label':case['target'],
            'inputs':[case['variants'][index]['input'] for index in indices],
            'variant_kind':case['variants'][variant_index]['kind'],
            'model_answers':model,'program_answers':program,
            'execution':[candidate['execution'][case_id][index] for index in indices],
            'code_sha256':digest(candidate['code'].encode()) if candidate['code'] is not None else None,
            'behavioral_state':state(program,model),
            'scope':'Saved behavioral comparison; does not identify internal reasoning or measure fresh target-model inference.'}


def verify(manifest,cohort,study,study_hash):
    if not isinstance(manifest,dict):raise ValueError('Review manifest must be an object')
    try:
        expected=build(cohort,study,study_hash,manifest['case_id'],manifest['candidate_id'],manifest['variant_index'])
    except (KeyError,TypeError) as error:
        raise ValueError('Missing review identity') from error
    if manifest!=expected:raise ValueError('Review differs from the exact saved study')
    return expected


def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='command',required=True)
    export=sub.add_parser('export');export.add_argument('case_id');export.add_argument('candidate_id');export.add_argument('variant',type=int);export.add_argument('output',type=Path)
    check=sub.add_parser('check');check.add_argument('manifest',type=Path);check.add_argument('--replay',action='store_true')
    args=parser.parse_args()
    cohort=json.loads((ROOT/'data/cohort.json').read_text())
    body=(ROOT/'results/study.json').read_bytes();study=json.loads(body);study_hash=digest(body)
    if args.command=='export':
        value=build(cohort,study,study_hash,args.case_id,args.candidate_id,args.variant)
        with args.output.open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')
        print('Saved source-bound review:',args.output)
        return
    value=verify(json.loads(args.manifest.read_text()),cohort,study,study_hash)
    report={'verified':True,'behavioral_state':value['behavioral_state'],'case_id':value['case_id'],'fresh_target_model_calls':0}
    if args.replay:
        native=native_adapter.load()
        candidate=next(row for row in study['programs'] if row['call_id']==value['candidate_id'])
        report['fresh_execution']=[execution.run(candidate['code'],native['process_input'](text,'lukaemon/bbh',value['task'])) for text in value['inputs']]
        report['execution_records_match']=report['fresh_execution']==value['execution']
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
