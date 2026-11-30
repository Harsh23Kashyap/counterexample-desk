import unittest
import metrics


class SelectionContract(unittest.TestCase):
    def test_missing_answers_never_agree(self):
        self.assertEqual(metrics.agrees(None,None),0)
        self.assertEqual(metrics.agrees('Yes',None),0)
        self.assertEqual(metrics.stability([None,None],['Yes','Yes']),'invalid')

    def test_variant_selection_changes_winner_using_only_training(self):
        model = [['Yes','No','No']]
        programs = [[['Yes','Yes','Yes']], [['No','No','No']]]
        self.assertEqual(metrics.select(model,programs,'original')['selected'],[0])
        self.assertEqual(metrics.select(model,programs,'augmented')['selected'],[1])
        self.assertEqual(metrics.select(model,programs,'invariance')['selected'],[0,1])

    def test_ties_average_without_removing_failed_predictions(self):
        model = [['Yes','Yes','Yes'], ['No','No','No']]
        programs = [[['Yes','Yes','Yes'],[None,None,None]], [[None,None,None],['No','No','No']]]
        selection = metrics.select(model,programs,'augmented')
        self.assertEqual(selection['selected'],[0,1])
        self.assertEqual(metrics.question_scores(model,programs,selection['selected']),[.5,.5])
        self.assertEqual(selection,metrics.select(model,programs,'augmented'))

    def test_all_failed_candidates_remain_tied_at_zero(self):
        programs = [[[None,None,None]], [[None,None,None]]]
        self.assertEqual(metrics.select([['Yes','No','Yes']],programs,'augmented')['selected'],[0,1])

    def test_known_paired_effects_and_task_weight(self):
        positive = metrics.paired_interval([[.25]*32,[.5]*32])
        self.assertEqual(positive['mean_pp'],37.5)
        self.assertEqual(positive['ci95_pp'],[37.5,37.5])
        negative = metrics.paired_interval([[-.5]*32,[0]*32])
        self.assertEqual(negative['ci95_pp'],[-25.,-25.])

    def test_stability_states_separate_model_drift(self):
        self.assertEqual(metrics.stability(['Yes','Yes'],['Yes','No']),'model_only')
        self.assertEqual(metrics.stability(['Yes','No'],['No','No']),'program_only')
        self.assertEqual(metrics.stability(['Yes','No'],['Yes','No']),'both_change')
        self.assertEqual(metrics.stability(['No','No'],['Yes','Yes']),'both_stable')


if __name__=='__main__':
    unittest.main()
