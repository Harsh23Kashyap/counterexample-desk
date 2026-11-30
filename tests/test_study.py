import copy
import unittest
import study
import validate


def fixture():
    cohort=[];model={};programs=[]
    for task in ('navigate','web_of_lies'):
        cases=[]
        for i in range(64):
            case={'id':task+str(i),'task':task,'split':'train' if i<32 else 'test','target':'Yes' if i%2 else 'No'}
            cases.append(case);cohort.append(case)
            model[case['id']]=['Yes','No','No'] if i%2 else [None,'Yes','No']
        for index in range(6):
            values={case['id']:([None,None,None] if index==5 else ['Yes','No','No'] if index%2 else ['No','No','Yes']) for case in cases}
            programs.append({'task':task,'call_id':task+str(index),'answers':values})
    return cohort,model,programs


class IndependentReconstruction(unittest.TestCase):
    def test_full_authored_fixture_reconstructs_all_metrics(self):
        cohort,model,programs=fixture()
        summary=study.summarize(cohort,model,programs)
        self.assertTrue(validate.validate_summary(cohort,model,programs,summary)['passed'])

    def test_independent_checker_rejects_changed_scores_and_denominators(self):
        cohort,model,programs=fixture()
        original=study.summarize(cohort,model,programs)
        for field in ('program_valid','program_total','program_correct'):
            summary=copy.deepcopy(original)
            summary['tasks']['navigate']['selectors']['augmented'][field]+=1
            with self.assertRaises(AssertionError):validate.validate_summary(cohort,model,programs,summary)
        summary=copy.deepcopy(original);summary['primary']['mean_pp']+=.01
        with self.assertRaises(AssertionError):validate.validate_summary(cohort,model,programs,summary)

    def test_test_label_mutation_cannot_change_selection(self):
        cohort,model,programs=fixture()
        first=study.summarize(cohort,model,programs)
        for case in cohort:
            if case['split']=='test':case['target']='No'
        second=study.summarize(cohort,model,programs)
        for task in first['tasks']:
            for method in first['tasks'][task]['selectors']:
                self.assertEqual(first['tasks'][task]['selectors'][method]['selected'],second['tasks'][task]['selectors'][method]['selected'])


if __name__=='__main__':unittest.main()
