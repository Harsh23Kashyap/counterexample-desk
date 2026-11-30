import copy
import unittest
import review


class SourceBoundReview(unittest.TestCase):
    def setUp(self):
        self.cohort=[{'id':'authored','task':'navigate','split':'test','target':'Yes',
                      'variants':[{'kind':kind,'input':kind+' input'} for kind in ('original','split_step','cancel_pair')]}]
        self.study={'model_answers':{'authored':['Yes','No',None]},'programs':[
            {'call_id':'code-00','task':'navigate','code':'def solve(x): return "Yes"',
             'answers':{'authored':['Yes','Yes','Yes']},
             'execution':{'authored':[{'status':'ok','output':'Yes'}]*3}}]}
        self.manifest=review.build(self.cohort,self.study,'authored-study-hash','authored','code-00',1)

    def test_export_roundtrip_preserves_model_only_drift(self):
        self.assertEqual(review.verify(self.manifest,self.cohort,self.study,'authored-study-hash'),self.manifest)
        self.assertEqual(self.manifest['behavioral_state'],'model_only')

    def test_forged_inputs_answers_study_and_extra_fields_are_rejected(self):
        for field,value in [('inputs',['changed','changed']),('model_answers',['No','No']),
                            ('study_sha256','different'),('behavioral_state','both_stable'),('extra','unregistered')]:
            changed=copy.deepcopy(self.manifest);changed[field]=value
            with self.assertRaises(ValueError):review.verify(changed,self.cohort,self.study,'authored-study-hash')

    def test_unknown_identity_or_boolean_variant_is_rejected(self):
        for case,candidate,variant in [('missing','code-00',1),('authored','missing',1),('authored','code-00',True)]:
            with self.assertRaises(ValueError):review.build(self.cohort,self.study,'hash',case,candidate,variant)

    def test_invalid_answer_is_a_separate_state(self):
        value=review.build(self.cohort,self.study,'hash','authored','code-00',2)
        self.assertEqual(value['behavioral_state'],'invalid')


if __name__=='__main__':unittest.main()
