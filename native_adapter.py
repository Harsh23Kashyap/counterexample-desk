"""Load selected pure functions from the pinned author source without its drivers."""
import ast
import hashlib
import json
from pathlib import Path
import re
import numpy as np

ROOT = Path(__file__).resolve().parent
FUNCTIONS = {
    'src/utils.py': {'extract_final_answer', 'normalize', 'match_answer_fuzzy',
                     'extract_code_explanation', 'compute_accuracy'},
    'src/datasets.py': {'process_input', 'construct_question_answering_prompts',
                        'construct_code_explanation_prompts'},
}


def load():
    manifest = json.loads((ROOT/'data/source-manifest.json').read_text())
    expected = {row['path']: row['sha256'] for row in manifest['files']}
    namespace = {'re': re, 'np': np}
    for relative, names in FUNCTIONS.items():
        path = ROOT/'sources/code-as-explanations'/relative
        body = path.read_bytes()
        if hashlib.sha256(body).hexdigest() != expected[relative]:
            raise ValueError('Author source identity mismatch: '+relative)
        tree = ast.parse(body)
        selected = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name in names]
        if {node.name for node in selected} != names:
            raise ValueError('Missing selected native function')
        future = ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0)
        module = ast.fix_missing_locations(ast.Module(body=[future, *selected], type_ignores=[]))
        exec(compile(module, str(path), 'exec'), namespace)
    return namespace


class Examples:
    """The two Dataset operations used by the native prompt constructor."""
    def __init__(self, rows):
        self.rows = list(rows)
        self.num_rows = len(self.rows)

    def __iter__(self):
        return iter(self.rows)

    def select(self, positions):
        return Examples(self.rows[position] for position in positions)


def task_prompt():
    path = ROOT/'sources/code-as-explanations/src/datasets.py'
    manifest = json.loads((ROOT/'data/source-manifest.json').read_text())
    expected = next(row['sha256'] for row in manifest['files'] if row['path']=='src/datasets.py')
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != expected:
        raise ValueError('Native prompt source identity mismatch')
    tree = ast.parse(body)
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name=='load_dataset')
    branch = next(node for node in function.body if isinstance(node, ast.If))
    assignment = branch.body[0]
    if not isinstance(assignment, ast.Assign) or assignment.targets[0].id != 'task_prompt':
        raise ValueError('Unexpected native task prompt AST')
    return ast.literal_eval(assignment.value)
