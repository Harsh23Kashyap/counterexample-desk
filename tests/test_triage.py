import copy
import unittest
import review
import triage


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.cohort = [{'id': 'q', 'task': 'navigate', 'split': 'test', 'target': 'Yes',
                        'variants': [{'input': value, 'kind': 'fixture'} for value in ('a', 'b', 'c')]}]
        self.study = {'model_answers': {'q': ['Yes', 'Yes', 'Yes']}, 'programs': [
            {'call_id': 'p', 'task': 'navigate', 'code': 'def solve(x): return "Yes"',
             'answers': {'q': ['Yes', 'No', 'Yes']},
             'execution': {'q': [{'status': 'ok', 'output': value} for value in ('Yes', 'No', 'Yes')]}}]}
        self.saved = review.build(self.cohort, self.study, 'a' * 64, 'q', 'p', 1)
        self.queue = {'schema': 'counterexample-desk-triage-v1', 'study_sha256': 'a' * 64,
                      'created_at': '2026-11-30T00:00:00Z',
                      'items': [{'review': self.saved, 'disposition': 'investigate', 'note': 'Check the changed instruction.'}]}

    def test_preserves_personal_note_without_changing_evidence(self):
        original = copy.deepcopy(self.study)
        self.assertEqual(triage.verify(self.queue, self.cohort, self.study, 'a' * 64), self.queue)
        self.assertEqual(self.study, original)

    def test_forged_evidence_and_stale_study_are_rejected(self):
        for change in ('evidence', 'study'):
            value = copy.deepcopy(self.queue)
            if change == 'evidence': value['items'][0]['review']['program_answers'] = ['Yes', 'Yes']
            else: value['study_sha256'] = 'b' * 64
            with self.assertRaises(ValueError): triage.verify(value, self.cohort, self.study, 'a' * 64)

    def test_duplicates_extra_fields_and_oversized_notes_are_rejected(self):
        for change in ('duplicate', 'extra', 'note'):
            value = copy.deepcopy(self.queue)
            if change == 'duplicate': value['items'].append(copy.deepcopy(value['items'][0]))
            elif change == 'extra': value['items'][0]['replacement_code'] = 'untrusted'
            else: value['items'][0]['note'] = 'x' * 1601
            with self.assertRaises(ValueError): triage.verify(value, self.cohort, self.study, 'a' * 64)


if __name__ == '__main__': unittest.main()
