"""Strict one-line function repair interfaces. Parsing never executes candidate code."""
import ast
import difflib

from .model import apply_edit


def target(source, name):
    return next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == name)


def render(source, name, reply, interface):
    fn = target(source, name)
    lines = source.splitlines(keepends=True)
    start, end = fn.lineno - 1, fn.end_lineno
    if interface == 'legacy':
        candidate, _ = apply_edit(source, reply, name)
    elif interface == 'statement':
        old = reply.get('original_statement')
        matches = [i for i in range(start+1,end) if lines[i].strip()==old]
        if len(matches)!=1:
            raise ValueError('Select an original statement that occurs exactly once')
        i = matches[0]
        new = reply.get('corrected_statement')
        if not isinstance(new,str) or len(new.strip().splitlines())!=1:
            raise ValueError('Provide one corrected statement without line numbers or a code fence')
        indent=lines[i][:len(lines[i])-len(lines[i].lstrip())]
        lines[i]=indent+new.strip()+'\n'
        candidate=''.join(lines)
    elif interface == 'indexed':
        n, line = reply.get('line'), reply.get('replacement')
        if type(n) is not int or not start + 1 < n <= end:
            raise ValueError('line must identify a numbered body line in the original function')
        if not isinstance(line,str) or len(line.splitlines()) != 1 or line != line.rstrip('\r\n'):
            raise ValueError('replacement must contain exactly one Python line')
        lines[n-1] = line+'\n'
        candidate = ''.join(lines)
    else:
        block = reply.get('function')
        if not isinstance(block,str) or len(block)>16000:
            raise ValueError('function must be the complete definition')
        lines[start:end] = [block.rstrip('\r\n')+'\n']
        candidate = ''.join(lines)
    old, new = source.splitlines(), candidate.splitlines()
    changes = [i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    if len(old)!=len(new) or len(changes)!=1 or not start < changes[0] < end:
        raise ValueError(f'Expected exactly one changed body line; observed {len(changes)} differing aligned lines and net length change {len(new)-len(old)}')
    try:
        compile(candidate, name+'.py','exec')
        node = target(candidate,name)
    except (SyntaxError,ValueError,StopIteration) as exc:
        raise ValueError(f'Invalid Python function: {exc}') from exc
    if ast.dump(node)==ast.dump(fn):
        raise ValueError('Edit has identical Python syntax tree (only whitespace or comments changed)')
    diff=''.join(difflib.unified_diff(source.splitlines(True),candidate.splitlines(True),'a/'+name+'.py','b/'+name+'.py'))
    return candidate,diff


def proposal(source, name, interface):
    fn = target(source,name)
    lines = source.splitlines()
    if interface=='statement':
        body=[s.strip() for s in lines[fn.lineno:fn.end_lineno]]
        choices=[s for s in body if s and not s.startswith('#') and body.count(s)==1]
        view='\n'.join(lines[fn.lineno-1:fn.end_lineno])
        fields={'original_statement':dict(type='string',enum=choices),
                'corrected_statement':dict(type='string',maxLength=400)}
        instruction='Repair the algorithm so that every example has its expected result. Select the buggy statement and write its corrected Python statement. The runner supplies indentation.'
    elif interface=='indexed':
        view='\n'.join(f'{n} |{lines[n-1]}' for n in range(fn.lineno,fn.end_lineno+1))
        fields={'line':dict(type='integer',minimum=fn.lineno+1,maximum=fn.end_lineno),
                'replacement':dict(type='string',maxLength=400)}
        instruction='Return the original absolute line number and its complete corrected Python line with indentation. Omit the number from replacement.'
    elif interface=='function':
        view='\n'.join(lines[fn.lineno-1:fn.end_lineno])
        fields={'function':dict(type='string',maxLength=16000)}
        instruction='Return the complete corrected function definition. Preserve all lines except the single faulty line, including blank lines and indentation.'
    else:
        view='\n'.join(lines[fn.lineno-1:fn.end_lineno])
        fields={k:dict(type='string',maxLength=240) for k in ('old','new','explanation')}
        instruction='Return the exact old and new lines with indentation and a short explanation. Change exactly one line.'
    return view, fields, instruction
