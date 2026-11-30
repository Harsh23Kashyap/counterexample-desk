"""Independent task checks: unit grid walks and recursive truth dependencies."""

def navigation(text):
    question, instructions = text.split('? ',1)
    assert question=='If you follow these instructions, do you return to the starting point'
    instructions,options = instructions.split('\nOptions:\n')
    assert options=='- Yes\n- No'
    sentences=instructions.split('. ')
    always=sentences[0]=='Always face forward'
    if always:sentences.pop(0)
    position=0j
    heading=1j
    for sentence in sentences:
        words=sentence.rstrip('.').split()
        if words[0]=='Turn':
            assert not always and len(words)==2
            heading*={'left':1j,'right':-1j,'around':-1}[words[1]]
        else:
            assert len(words) in [3,4] and words[0]=='Take' and words[2] in ['step','steps']
            count=int(words[1]);assert 0<=count<=10000
            direction=words[3] if len(words)==4 else 'forward'
            for _ in range(count):
                position+=heading*{'forward':1,'backward':-1,'left':1j,'right':-1j}[direction]
    return 'Yes' if position==0j else 'No'


def truth_chain(text):
    assert text.startswith('Question: ')
    body,question=text[len('Question: '):].rsplit('. Does ',1)
    words=question.split();assert words[1:]==['tell','the','truth?']
    definitions={}
    for statement in body.split('. '):
        parts=statement.split();name=parts[0]
        assert name not in definitions
        if len(parts)==4 and parts[1:]==['tells','the','truth']:
            definitions[name]=True
        elif len(parts)==2 and parts[1]=='lies':
            definitions[name]=False
        else:
            assert parts[1]=='says'
            assert parts[3:] in [['lies'],['tells','the','truth']]
            definitions[name]=(parts[2],parts[3]=='tells')
    def evaluate(name,stack):
        assert name not in stack
        value=definitions[name]
        if type(value) is bool:return value
        reference,positive=value
        other=evaluate(reference,stack|{name})
        return other if positive else not other
    return 'Yes' if evaluate(words[0],set()) else 'No'


def answer(task,text):
    return navigation(text) if task=='navigate' else truth_chain(text)
