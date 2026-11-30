import json
from pathlib import Path
import tempfile
import unittest
import collect


class CollectionLedger(unittest.TestCase):
    def test_resume_never_repeats_a_saved_request(self):
        calls=[]
        def transport(request):
            calls.append(request)
            return b'{"message":{"content":"fixture"}}'
        plan=[{'call_id':'fixture','request_sha256':'registered','request':{'example':1}}]
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            first=collect.collect_plan(plan,directory,transport)
            self.assertEqual(first,collect.collect_plan(plan,directory,transport))
            self.assertEqual(len(calls),1)
            changed=[{**plan[0],'request_sha256':'changed'}]
            with self.assertRaises(ValueError):collect.collect_plan(changed,directory,transport)

    def test_invalid_response_retains_exact_bytes_and_missing_answer(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            result=collect.collect_plan([{'call_id':'bad','request_sha256':'x','request':{}}],directory,lambda request:b'not json')
            self.assertEqual((directory/'bad.response.bin').read_bytes(),b'not json')
            self.assertEqual(result[0]['response']['message']['content'],'')

    def test_transport_failure_stops_without_implicit_retry(self):
        attempts=[]
        def fail(request):
            attempts.append(1)
            raise TimeoutError('authored failure')
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            plan=[{'call_id':'failure','request_sha256':'x','request':{}}]
            with self.assertRaises(TimeoutError):collect.collect_plan(plan,directory,fail)
            with self.assertRaises(RuntimeError):collect.collect_plan(plan,directory,fail)
            self.assertEqual(len(attempts),1)

    def test_orphaned_raw_response_cannot_trigger_duplicate_model_call(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            (directory/'orphan.response.bin').write_bytes(b'already acquired')
            def forbidden(request):
                self.fail('Collector repeated an acquired call')
            with self.assertRaises(RuntimeError):
                collect.collect_plan([{'call_id':'orphan','request_sha256':'x','request':{}}],directory,forbidden)


if __name__=='__main__':unittest.main()
