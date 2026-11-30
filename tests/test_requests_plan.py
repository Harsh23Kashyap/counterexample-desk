import copy
import json
from pathlib import Path
import unittest
import requests_plan


class RequestIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cohort = json.loads(Path('data/cohort.json').read_text())
        cls.manifest = json.loads(Path('data/model-manifest.json').read_text())
        cls.plan = requests_plan.targets(cls.cohort,cls.manifest)

    def test_plan_uses_every_case_and_variant_without_labels(self):
        self.assertEqual(len(self.plan),384)
        changed = copy.deepcopy(self.cohort)
        for case in changed:
            case['target'] = 'FORBIDDEN_TEST_LABEL'
        self.assertEqual(self.plan,requests_plan.targets(changed,self.manifest))
        self.assertEqual(len({call['request']['options']['seed'] for call in self.plan}),384)

    def test_program_examples_cannot_access_test_answers(self):
        records = [{'call_id':call['call_id'],'request_sha256':call['request_sha256'],
                    'response':{'message':{'content':'<FINAL_ANSWER>Yes</FINAL_ANSWER>'}}} for call in self.plan]
        first = requests_plan.code_requests(self.cohort,self.manifest,records)
        for record,call in zip(records,self.plan):
            if call['split']=='test':
                record['response']['message']['content'] = '<FINAL_ANSWER>No</FINAL_ANSWER>'
        self.assertEqual(first,requests_plan.code_requests(self.cohort,self.manifest,records))
        training = {case['id'] for case in self.cohort if case['split']=='train'}
        self.assertEqual(len(first),12)
        self.assertTrue(all(set(call['example_ids'])<=training for call in first))

    def test_missing_training_answers_stop_without_replacement(self):
        records = [{'call_id':call['call_id'],'request_sha256':call['request_sha256'],
                    'response':{'message':{'content':'no parseable answer'}}} for call in self.plan]
        with self.assertRaises(ValueError):
            requests_plan.code_requests(self.cohort,self.manifest,records)


if __name__=='__main__':
    unittest.main()
