"""Training-only selection and paired question-level tracking summaries."""
from fractions import Fraction
import numpy as np


def agrees(program, model):
    return int(program in ('Yes', 'No') and model in ('Yes', 'No') and program == model)


def select(training_model, training_programs, selector):
    if not training_model or any(len(row)!=3 for row in training_model):
        raise ValueError('Expected three model inputs per training question')
    if not training_programs:
        raise ValueError('Candidate pool must be retained')
    scores = []
    for candidate in training_programs:
        if len(candidate)!=len(training_model) or any(len(row)!=3 for row in candidate):
            raise ValueError('Program cohort mismatch')
        if selector == 'original':
            score = Fraction(sum(agrees(p[0], m[0]) for p,m in zip(candidate,training_model)),len(candidate))
        elif selector == 'augmented':
            score = Fraction(sum(agrees(p[v], m[v]) for p,m in zip(candidate,training_model) for v in range(3)),3*len(candidate))
        elif selector == 'invariance':
            score = Fraction(sum(agrees(p[0], p[v]) for p in candidate for v in (1,2)),2*len(candidate))
        else:
            raise ValueError('Unknown selector')
        scores.append(score)
    maximum = max(scores)
    return {'selected': [i for i,score in enumerate(scores) if score==maximum],
            'scores': [{'numerator':score.numerator,'denominator':score.denominator} for score in scores]}


def question_scores(model, programs, selected, original_only=False):
    if not selected or len(set(selected)) != len(selected):
        raise ValueError('Expected nonempty distinct selected candidates')
    if any(index<0 or index>=len(programs) for index in selected):
        raise ValueError('Candidate outside pool')
    if any(len(candidate)!=len(model) for candidate in programs):
        raise ValueError('Program cohort mismatch')
    variants = (0,) if original_only else (0,1,2)
    return [float(Fraction(sum(agrees(programs[index][q][v],answers[v])
                               for index in selected for v in variants),len(selected)*len(variants)))
            for q,answers in enumerate(model)]


def paired_interval(task_differences, draws=10000, seed=1702):
    if len(task_differences)!=2 or any(len(task)!=32 for task in task_differences):
        raise ValueError('Registered endpoint requires two tasks of32held-out questions')
    rng = np.random.RandomState(seed)
    boot = np.zeros(draws)
    for task in task_differences:
        values = np.asarray(task,dtype=float)
        if not np.isfinite(values).all():
            raise ValueError('Missing query score')
        boot += values[rng.randint(0,len(values),size=(draws,len(values)))].mean(axis=1)/2
    return {'mean_pp':float(np.mean([np.mean(task) for task in task_differences])*100),
            'ci95_pp':[float(x*100) for x in np.percentile(boot,[2.5,97.5])],
            'draws':draws,'seed':seed,'unit':'paired held-out question, stratified by task'}


def stability(program, model):
    if len(program)!=2 or len(model)!=2:
        raise ValueError('Expected original and one variant')
    if any(answer not in ('Yes','No') for answer in [*program,*model]):
        return 'invalid'
    p = program[0]!=program[1]
    m = model[0]!=model[1]
    return ('both_change' if p else 'model_only') if m else ('program_only' if p else 'both_stable')
