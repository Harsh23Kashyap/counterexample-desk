"""Fresh program execution against the frozen inputs; no target model requests."""
import json
from pathlib import Path
import collect
import execution
import native_adapter
import study

ROOT=Path(__file__).resolve().parent


def main():
    collect.verify_freeze()
    first=json.loads((ROOT/'results/study.json').read_text())
    cohort=json.loads((ROOT/'data/cohort.json').read_text())
    native=native_adapter.load()
    programs=[]
    for candidate in first['programs']:
        fresh={'call_id':candidate['call_id'],'task':candidate['task'],'code':candidate['code'],
               'answers':{},'execution':{}}
        for case in cohort:
            if case['task']!=candidate['task']:continue
            outputs=[execution.run(candidate['code'],native['process_input'](variant['input'],'lukaemon/bbh',case['task'])) for variant in case['variants']]
            fresh['execution'][case['id']]=outputs
            fresh['answers'][case['id']]=[study.answer(native,row['output'],program=True) if row['status']=='ok' else None for row in outputs]
        programs.append(fresh)
        print('fresh programs',len(programs),'/',len(first['programs']),flush=True)
    summary=study.summarize(cohort,first['model_answers'],programs)
    outcomes_equal=all(a['execution']==b['execution'] for a,b in zip(programs,first['programs']))
    predictions_equal=all(a['answers']==b['answers'] for a,b in zip(programs,first['programs']))
    report={'passed':predictions_equal and summary==first['summary'],
            'execution_records_equal':outcomes_equal,'predictions_equal':predictions_equal,
            'summary_equal':summary==first['summary'],'fresh_programs':len(programs),
            'target_model_calls':0,'scope':'Fresh execution of saved programs and all metrics, not fresh target model inference.'}
    collect.save_once(ROOT/'results/fresh-programs.json',programs)
    collect.save_once(ROOT/'results/reproduction.json',report)
    if not report['passed']:raise RuntimeError('Fresh program reproduction differs; retained without rerun')


if __name__=='__main__':main()
