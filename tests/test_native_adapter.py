import unittest
import native_adapter


class NativeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = native_adapter.load()

    def test_parsing_keeps_invalid_answers_missing(self):
        extract = self.native['extract_final_answer']
        match = self.native['match_answer_fuzzy']
        self.assertEqual(match(extract('<FINAL_ANSWER>Yes.</FINAL_ANSWER>'), ['Yes','No']), 'Yes')
        self.assertIsNone(match(extract('Probably yes'), ['Yes','No']))
        self.assertIsNone(match(extract('<FINAL_ANSWER>Yes or No</FINAL_ANSWER>'), ['Yes','No']))

    def test_native_input_processing_is_explicit(self):
        process = self.native['process_input']
        self.assertEqual(process('Question: Alice lies.', 'lukaemon/bbh', 'web_of_lies'), 'Alice lies.')
        self.assertEqual(process('Turn left.', 'lukaemon/bbh', 'navigate'), 'Turn left.')

    def test_prompt_constructor_uses_only_registered_examples(self):
        examples = native_adapter.Examples([{'input': 'one', 'answer': 'Yes'}, {'input': 'two', 'answer': 'No'}])
        native_adapter.np.random.seed(1701)
        prompts, subsets = self.native['construct_code_explanation_prompts'](
            examples, native_adapter.task_prompt(), num_examples=2, num_explanations=2, train_subset=[0,1])
        self.assertEqual(len(prompts), 2)
        self.assertTrue(all(set(subset)=={0,1} for subset in subsets))
        self.assertIn('Q: one\nA: Yes', prompts[0][1]['content'])
        self.assertIn('def solve(x)', prompts[0][1]['content'])

    def test_code_extraction_does_not_execute_code(self):
        code = 'def solve(x): return "Yes"'
        self.assertEqual(self.native['extract_code_explanation']('```python\n'+code+'\n```'), code)


if __name__=='__main__':
    unittest.main()
