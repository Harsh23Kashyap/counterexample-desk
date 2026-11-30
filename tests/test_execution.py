import sys
import unittest
import execution

class RestrictedExecution(unittest.TestCase):
    def test_rejects_external_io_and_reflection_before_execution(self):
        for code in ['import os\ndef solve(x): return os.getcwd()', 'def solve(x): return open(x).read()', 'def solve(x): return x.__class__', 'def solve(x): return globals()', 'import re as __hidden\ndef solve(x): return x', 'from re import search as __hidden\ndef solve(x): return x']:
            self.assertEqual(execution.run(code,'fixture')['status'],'unsupported_code')

    def test_rejects_top_level_example_calls(self):
        with self.assertRaises(ValueError):execution.inspect_code('def solve(x): return x\nsolve("example")')

    @unittest.skipUnless(sys.platform=='darwin','macOS sandbox execution')
    def test_runs_string_and_regex_logic(self):
        code='import re\ndef solve(x):\n return "Yes" if len(re.findall(r"a",x))==2 else "No"'
        self.assertEqual(execution.run(code,'abba'),{'status':'ok','output':'Yes'})

    @unittest.skipUnless(sys.platform=='darwin','macOS sandbox execution')
    def test_keeps_program_errors_distinct_from_answers(self):
        self.assertEqual(execution.run('def solve(x): return 1/0','fixture'),{'status':'program_error','error_type':'ZeroDivisionError'})

    @unittest.skipUnless(sys.platform=='darwin','macOS sandbox execution')
    def test_bounds_infinite_computation(self):
        result=execution.run('def solve(x):\n while True: pass','fixture')
        self.assertTrue(result['status']=='timeout' or (result['status']=='process_error' and result['returncode'] in [-9,-24]),result)

    @unittest.skipUnless(sys.platform=='darwin','macOS sandbox execution')
    def test_resident_memory_watchdog_stops_growth(self):
        code='def solve(x):\n values=[]\n while True:\n  values.append(x+str(len(values)))'
        self.assertEqual(execution.run(code,'a'*8192,memory_limit_kib=32*1024)['status'],'memory_limit')

if __name__=='__main__':unittest.main()
