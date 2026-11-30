"""Exact task oracles and meaning-preserving variants for two structured BBH tasks."""
import re

NAV_PREFIX = 'If you follow these instructions, do you return to the starting point? '
NAV_SUFFIX = '\nOptions:\n- Yes\n- No'


def navigation_instructions(text):
    if not text.startswith(NAV_PREFIX) or not text.endswith(NAV_SUFFIX):
        raise ValueError('Unsupported navigation framing')
    body = text[len(NAV_PREFIX):-len(NAV_SUFFIX)]
    always = body.startswith('Always face forward. ')
    if always:
        body = body[len('Always face forward. '):]
    instructions = []
    for sentence in body.strip().split('. '):
        move = re.fullmatch(r'Take (\d+) steps?(?: (forward|backward|left|right))?\.?', sentence)
        turn = re.fullmatch(r'Turn (left|right|around)\.?', sentence)
        if move:
            instructions.append(('move',int(move[1]),move[2] or 'forward'))
        elif turn:
            if always:
                raise ValueError('Turn contradicts always-forward framing')
            instructions.append(('turn',turn[1]))
        else:
            raise ValueError('Unsupported navigation instruction: '+sentence)
    if not instructions:
        raise ValueError('No navigation instructions')
    return always,instructions


def navigation_answer(text):
    _,instructions = navigation_instructions(text)
    x = y = heading = 0
    for instruction in instructions:
        if instruction[0]=='turn':
            heading = (heading+{'left':-1,'right':1,'around':2}[instruction[1]])%4
        else:
            _,count,direction = instruction
            bearing = (heading+{'forward':0,'backward':2,'left':-1,'right':1}[direction])%4
            dx,dy = [(0,1),(1,0),(0,-1),(-1,0)][bearing]
            x += dx*count
            y += dy*count
    return 'Yes' if (x,y)==(0,0) else 'No'


def render_navigation(always,instructions):
    lines = []
    for instruction in instructions:
        if instruction[0]=='turn':
            lines.append('Turn '+instruction[1]+'.')
        else:
            _,count,direction=instruction
            lines.append(f'Take {count} {"step" if count==1 else "steps"} {direction}.')
    return NAV_PREFIX+('Always face forward. ' if always else '')+' '.join(lines)+NAV_SUFFIX


def truth_parts(text):
    prefix = 'Question: '
    if not text.startswith(prefix):
        raise ValueError('Unsupported truth-chain framing')
    match = re.fullmatch(r'(.*) Does (\w+) tell the truth\?', text[len(prefix):])
    if match is None:
        raise ValueError('Unsupported truth-chain question')
    statements = match[1].split('. ')
    statements = [s.removesuffix('.') for s in statements]
    facts, relations = {}, {}
    for sentence in statements:
        fact = re.fullmatch(r'(\w+) (tells the truth|lies)', sentence)
        relation = re.fullmatch(r'(\w+) says (\w+) (tells the truth|lies)', sentence)
        if fact:
            if fact[1] in facts or fact[1] in relations:
                raise ValueError('Repeated truth-chain definition')
            facts[fact[1]] = fact[2]=='tells the truth'
        elif relation:
            if relation[1] in facts or relation[1] in relations:
                raise ValueError('Repeated truth-chain definition')
            relations[relation[1]] = (relation[2],relation[3]=='tells the truth')
        else:
            raise ValueError('Unsupported truth-chain statement: '+sentence)
    return statements,match[2],facts,relations


def truth_answer(text):
    _,question,known,pending = truth_parts(text)
    while pending:
        ready = [name for name,(reference,_) in pending.items() if reference in known]
        if not ready:
            raise ValueError('Unresolved or cyclic truth chain')
        for name in ready:
            reference,claim = pending.pop(name)
            known[name] = known[reference]==claim
    if question not in known:
        raise ValueError('Unknown queried person')
    return 'Yes' if known[question] else 'No'


def answer(task,text):
    if task=='navigate':
        return navigation_answer(text)
    if task=='web_of_lies':
        return truth_answer(text)
    raise ValueError('Unsupported task')


def variants(task,text):
    if task=='navigate':
        always,instructions = navigation_instructions(text)
        i=next(i for i,op in enumerate(instructions) if op[0]=='move')
        _,count,direction=instructions[i]
        first=min(1,count)
        split=instructions[:i]+[('move',first,direction),('move',count-first,direction)]+instructions[i+1:]
        return [('split_step',render_navigation(always,split)),('cancel_pair',render_navigation(always,instructions+[('move',1,'right'),('move',1,'left')]))]
    statements,question,facts,relations = truth_parts(text)
    names = sorted(set(facts)|set(relations)|{name for name,_ in relations.values()})
    mapping = {name:f'Person_{i}' for i,name in enumerate(names)}
    pattern = r'\b(?:'+'|'.join(re.escape(n) for n in sorted(names,key=len,reverse=True))+r')\b'
    renamed = re.sub(pattern,lambda m:mapping[m[0]],text)
    reordered = 'Question: '+'. '.join(reversed(statements))+'. Does '+question+' tell the truth?'
    return [('entity_rename',renamed),('statement_reorder',reordered)]
