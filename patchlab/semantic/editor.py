"""Function-local, occurrence-addressed edits with public execution localization."""
import ast
import difflib
import math
from collections import Counter

from ..edits import proposal, render, target


def score_lines(rows):
    fail, passed = Counter(), Counter()
    failures = sum(not row['passed'] for row in rows)
    for row in rows:
        counts = passed if row['passed'] else fail
        counts.update(set(row.get('lines', [])))
    return {n: hits / math.sqrt(failures * (hits + passed[n])) for n,hits in fail.items()}


class Editor:
    def __init__(self, source, name, interface):
        self.source, self.name, self.interface = source, name, interface
        self.lines = source.splitlines()
        self.fn = target(source,name)
        self.addresses = sorted({n.lineno for n in ast.walk(self.fn)
                                 if isinstance(n, ast.stmt) and n.lineno > self.fn.lineno
                                 and not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))
                                 and not (isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant))})

    def prompt(self, rows):
        scores = score_lines(rows)
        ordered = sorted(self.addresses,key=lambda n:(-scores.get(n,0),n))
        # Omit non-executable documentation. Keep all executable continuation lines.
        doc = self.fn.body[0] if ast.get_docstring(self.fn) else None
        view = '\n'.join(f'{i}: {self.lines[i-1]}' for i in range(self.fn.lineno,self.fn.end_lineno+1)
                         if doc is None or not doc.lineno<=i<=doc.end_lineno)
        if self.interface=='statement':
            _,fields,instruction=proposal(self.source,self.name,'statement')
        else:
            cap=1 if self.interface=='line' else 3
            fields={'location':dict(type='string',enum=[str(n) for n in ordered]),
                    'replacement':dict(type='array',minItems=1,maxItems=cap,items=dict(type='string',maxLength=320))}
            instruction=f'Correct the observed failure. Replace one numbered source line by 1 to {cap} Python lines. The host adds the original indentation. Use four extra spaces for nested code. Preserve the signature.'
        return view,fields,instruction

    def evidence(self, rows):
        scores=score_lines(rows)
        ranking=sorted(self.addresses,key=lambda n:(-scores.get(n,0),n))
        return dict(observations=[{k:v for k,v in row.items() if k!='lines'} for row in rows],
                    failing_path_scores=[(n,round(scores[n],3)) for n in ranking[:6] if n in scores])

    def apply(self, edit):
        if self.interface=='statement':
            return render(self.source,self.name,edit,'statement')
        location=edit.get('location')
        if not isinstance(location,str) or location not in {str(n) for n in self.addresses}:
            raise ValueError('Choose an available statement line identifier')
        n=int(location)
        replacement=edit.get('replacement')
        cap=1 if self.interface=='line' else 3
        if not isinstance(replacement,list) or not 1<=len(replacement)<=cap:
            raise ValueError(f'Return between one and {cap} lines')
        for line in replacement:
            if not isinstance(line,str) or not line.strip() or len(line)>320 or any(c in line for c in '\r\n\t\f\v') or len(line.splitlines())!=1:
                raise ValueError('Each replacement must be one nonempty physical line')
        indent=self.lines[n-1][:len(self.lines[n-1])-len(self.lines[n-1].lstrip())]
        if replacement[0]!=replacement[0].lstrip():
            raise ValueError('Omit the inherited indentation on the first replacement line')
        candidate='\n'.join(self.lines[:n-1]+[indent+s for s in replacement]+self.lines[n:])+'\n'
        try:
            compile(candidate,self.name+'.py','exec')
            old_tree,new_tree=ast.parse(self.source),ast.parse(candidate)
            new_fn=target(candidate,self.name)
        except (SyntaxError,ValueError,StopIteration) as exc:
            raise ValueError(f'Invalid Python: {exc}') from exc
        if ast.dump(self.fn)==ast.dump(new_fn):
            raise ValueError('Unchanged function syntax')
        for tree in (old_tree,new_tree):
            for fn in tree.body:
                if isinstance(fn,ast.FunctionDef) and fn.name==self.name:
                    fn.body=[]
        if ast.dump(old_tree)!=ast.dump(new_tree):
            raise ValueError('Edit changed code outside the function body')
        diff=''.join(difflib.unified_diff(self.source.splitlines(True),candidate.splitlines(True),'a/'+self.name+'.py','b/'+self.name+'.py'))
        return candidate,diff
