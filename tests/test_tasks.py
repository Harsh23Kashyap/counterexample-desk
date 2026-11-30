import unittest
import tasks
import reference_tasks

class MeaningPreservation(unittest.TestCase):
    def check(self,task,text,expected):
        self.assertEqual(tasks.answer(task,text),expected)
        self.assertEqual(reference_tasks.answer(task,text),expected)
        for _,variant in tasks.variants(task,text):
            self.assertNotEqual(variant,text)
            self.assertEqual(tasks.answer(task,variant),expected)
            self.assertEqual(reference_tasks.answer(task,variant),expected)

    def test_turns_and_relative_steps(self):
        self.check('navigate',tasks.NAV_PREFIX+'Turn right. Take 2 steps. Turn left. Take 1 step left. Take 1 step backward.'+tasks.NAV_SUFFIX,'No')

    def test_return_with_zero_step_split_and_inverse_pair(self):
        self.check('navigate',tasks.NAV_PREFIX+'Always face forward. Take 1 step left. Take 1 step right.'+tasks.NAV_SUFFIX,'Yes')

    def test_rotated_right_and_left_are_relative_to_heading(self):
        self.check('navigate',tasks.NAV_PREFIX+'Turn right. Take 2 steps left. Take 2 steps backward. Turn around. Take 2 steps left. Take 2 steps backward.'+tasks.NAV_SUFFIX,'Yes')

    def test_false_initial_fact_and_reordered_dependencies(self):
        self.check('web_of_lies','Question: Alice lies. Bob says Alice lies. Carol says Bob lies. Does Carol tell the truth?','No')

    def test_names_do_not_change_truth(self):
        self.check('web_of_lies','Question: Dawn tells the truth. Alice says Dawn lies. Bob says Alice lies. Does Bob tell the truth?','Yes')

    def test_cycles_are_not_silently_defaulted(self):
        text='Question: Alice says Bob lies. Bob says Alice lies. Does Bob tell the truth?'
        with self.assertRaises(ValueError):tasks.truth_answer(text)
        with self.assertRaises(AssertionError):reference_tasks.truth_chain(text)

    def test_unknown_instruction_is_rejected(self):
        with self.assertRaises(ValueError):tasks.navigation_answer(tasks.NAV_PREFIX+'Teleport home.'+tasks.NAV_SUFFIX)

if __name__=='__main__':unittest.main()
