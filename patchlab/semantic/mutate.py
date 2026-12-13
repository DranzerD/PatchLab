"""A fixed, model-free search over small AST/token changes, driven by public coverage."""
import ast
from io import StringIO
import tokenize

from ..sprint import IMAGE
from ..verifier import evaluate
from ..algorithms import key
from .editor import Editor, score_lines

MAX_CANDIDATES=16
OPERATORS={'<':'<=','<=':'<','>':'>=','>=':'>','==':'!=','!=':'==','+':'-','-':'+',
           'and':'or','or':'and'}


def changes(source,name,rows):
    editor=Editor(source,name,'line')
    scores=score_lines(rows)
    candidates=[]
    def add(line,start,end,text,family):
        if line not in editor.addresses:
            return
        old=editor.lines[line-1]
        replacement=(old[:start]+text+old[end:]).lstrip()
        candidates.append((-scores.get(line,0),family,line,start,replacement))
    for token in tokenize.generate_tokens(StringIO(source).readline):
        line,col=token.start
        if token.string in OPERATORS:
            add(line,col,token.end[1],OPERATORS[token.string],0)
    for node in ast.walk(editor.fn):
        if not hasattr(node,'lineno') or node.lineno!=node.end_lineno:
            continue
        # AST columns are UTF-8 byte offsets. Evaluate ASCII spans only.
        if not editor.lines[node.lineno-1].isascii():
            continue
        text=ast.get_source_segment(source,node)
        if isinstance(node,ast.Constant) and type(node.value) is int:
            for step in (-1,1):
                add(node.lineno,node.col_offset,node.end_col_offset,str(node.value+step),1)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='len':
            for step in ('- 1','+ 1'):
                add(node.lineno,node.col_offset,node.end_col_offset,f'({text} {step})',2)
    seen=set()
    for _,_,line,_,replacement in sorted(candidates):
        edit=dict(location=str(line),replacement=[replacement])
        try:
            candidate,diff=editor.apply(edit)
        except ValueError:
            continue
        if candidate not in seen:
            seen.add(candidate)
            yield candidate,diff,edit


def search(task,source,hidden,record):
    rows=evaluate(source,task.public,IMAGE,task,trace=True)
    record['baseline']=rows
    record['verdict']='rejected'
    if all(r['passed'] for r in rows):
        record['verdict']='unreproduced'
        return
    reserved={key(x) for x in [*task.public,*hidden]}
    probes=[x for x in task.heldout(96521) if key(x) not in reserved][:8]
    for candidate,diff,edit in changes(source,task.name,rows):
        if len(record['attempts'])>=MAX_CANDIDATES:
            break
        attempt=dict(valid=True,proposal=edit,diff=diff,development=evaluate(candidate,task.public,IMAGE,task))
        record['attempts'].append(attempt)
        if not all(r['passed'] for r in attempt['development']):
            continue
        attempt['generated_results']=evaluate(candidate,probes,IMAGE,task) if probes else []
        if not all(r['passed'] for r in attempt['generated_results']):
            continue
        record['heldout']=evaluate(candidate,hidden,IMAGE,task)
        record['verdict']='verified' if all(r['passed'] for r in record['heldout']) else 'false_acceptance'
        break
