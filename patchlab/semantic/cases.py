"""Frozen fresh-task domains and independent behavioral graders."""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
import random
import re

from ..algorithms import key


def fractional(value):
    q=Fraction(value)
    whole, rem=divmod(abs(q.numerator),q.denominator)
    sign='-' if q<0 else ''
    if not rem:
        return sign+str(whole)
    return sign+(f'{whole} ' if whole else '')+f'{rem}/{q.denominator}'


def natural_list(items):
    return ' and '.join([', '.join(items[:-1]),items[-1]]) if len(items)>1 else ''.join(items)


def hanoi(n,start,end):
    initial=(start,)*n
    queue=deque([(initial,[])])
    seen={initial}
    while queue:
        poles,steps=queue.popleft()
        if poles==(end,)*n:
            return steps
        for i,src in enumerate(poles):
            if src in poles[:i]:
                continue
            for dst in (1,2,3):
                if dst==src or dst in poles[:i]:
                    continue
                nxt=poles[:i]+(dst,)+poles[i+1:]
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt,steps+[[src,dst]]))


def knapsack(capacity,items):
    groups=(c for n in range(len(items)+1) for c in combinations(items,n))
    return max(sum(v for w,v in c) for c in groups if sum(w for w,v in c)<=capacity)


def palindrome(digits):
    n=int(''.join(map(str,digits)))+1
    while str(n)!=str(n)[::-1]:
        n+=1
    return list(map(int,str(n)))


def wraps(text,width):
    # A concrete witness; matches() also accepts other legal partitions.
    forbidden={i for m in re.finditer(r'[^ ]+',text) if len(m.group())<=width
               for i in range(m.start()+1,m.end())}
    lines=[]
    start=0
    while start<len(text):
        end=max(i for i in range(start+1,min(start+width,len(text))+1) if i not in forbidden)
        lines.append(text[start:end])
        start=end
    return lines


@dataclass(frozen=True)
class Case:
    name:str
    contract:str
    public:list
    oracle:object
    domain:object
    draw:object
    adapter:str|None=None

    def valid(self,args):
        try:
            return type(args) is list and self.domain(*args)
        except (ValueError,TypeError,IndexError,ZeroDivisionError):
            return False

    def heldout(self,seed):
        rng=random.Random(f'{seed}/{self.name}')
        out={key([digits]):[digits] for digits in ([9,9,9],[9,9,9,9])} if self.name=="next_palindrome" else {}
        for _ in range(2000):
            args=self.draw(rng)
            if self.valid(args) and args not in self.public:
                out[key(args)]=args
            if len(out)==24:
                break
        return list(out.values())

    def matches(self,args,actual,expected):
        if self.name!='wrap':
            return key(actual)==key(expected)
        text,width=args
        if not isinstance(actual,list) or any(type(x) is not str or len(x)>width or (text and not x) for x in actual):
            return False
        if ''.join(actual)!=text or (not text and len(actual)>1):
            return False
        boundaries=set()
        count=0
        for line in actual[:-1]:
            count+=len(line)
            boundaries.add(count)
        return all(not any(m.start()<b<m.end() for b in boundaries)
                   for m in re.finditer(r'[^ ]+',text) if len(m.group())<=width)


def integer(n,lo,hi):
    return type(n) is int and lo<=n<=hi


def pal_draw(rng):
    s=str(rng.randint(0,99))
    return list(map(int,s+s[-2::-1] if rng.randrange(2) else s+s[::-1]))


def heap_domain(a,k):
    if type(a) is not list or len(a)>9 or not all(integer(x,-20,20) for x in a) or len(set(a))!=len(a) or not integer(k,0,9):
        return False
    ordered=sorted(a)
    return all(abs(i-ordered.index(x))<=k for i,x in enumerate(a))


def heap_draw(rng):
    a=rng.sample(range(-9,10),rng.randrange(1,9))
    return [a,rng.randint(max(abs(i-sorted(a).index(x)) for i,x in enumerate(a)),len(a))]


def subsequence_draw(rng):
    start=rng.randrange(-2,5)
    return [start,start+rng.randrange(7),rng.randint(1,4)]


FRESH={t.name:t for t in (
    Case('knapsack','Maximum value of a subset of positive-weight items within capacity.',
         [[3,[[3,9]]],[2,[[1,5]]],[0,[]]],knapsack,
         lambda c,a:integer(c,0,12) and type(a) is list and len(a)<=7 and all(type(x) is list and len(x)==2 and integer(x[0],1,8) and integer(x[1],0,20) for x in a),
         lambda r:[r.randrange(12),[[r.randint(1,7),r.randrange(16)] for _ in range(r.randrange(7))]]),
    Case('next_palindrome','Next strictly larger palindrome as decimal digits, given canonical palindrome digits.',
         [[[9]],[[1,2,1]],[[9,9]]],palindrome,
         lambda a:type(a) is list and 1<=len(a)<=4 and all(integer(x,0,9) for x in a) and a==a[::-1] and (len(a)==1 or a[0]!=0),
         lambda r:[pal_draw(r)]),
    Case('subsequences','All ascending k-tuples from range(a,b), represented as lists in lexicographic order.',
         [[1,5,2],[1,2,2],[0,3,1]],lambda a,b,k:[list(x) for x in combinations(range(a,b),k)],
         lambda a,b,k:integer(a,-3,6) and integer(b,a,a+7) and integer(k,1,5),
         subsequence_draw),
    Case('wrap','Partition text into width-bounded lines, preserve every character, avoid splitting a word that fits.',
         [['abcd',6],['abcdef',3],['a bc',2]],wraps,
         lambda s,w:type(s) is str and len(s)<=24 and set(s)<=set(' abcdef') and integer(w,1,10),
         lambda r:[' '.join(''.join(r.choices('abcdef',k=r.randint(1,6))) for _ in range(r.randint(1,3))),r.randint(2,8)]),
    Case('kheapsort','Yield ascending unique integers from a list displaced by at most k positions.',
         [[[2,1,3],1],[[1,2],0],[[],0]],lambda a,k:sorted(a),heap_domain,heap_draw,'generator'),
    Case('hanoi','Shortest legal moves of height disks from start to end; return list of peg-pair tuples.',
         [[1,1,3],[0,2,3],[2,3,1]],hanoi,
         lambda n,s,e:integer(n,0,4) and integer(s,1,3) and integer(e,1,3) and s!=e,
         lambda r:[r.randrange(5),*r.sample([1,2,3],2)],'tuple_pairs'),
    Case('natural_list','Format string list with comma separators and final "and"; empty list gives an empty string.',
         [[[]],[['red']],[['a','b','c']]],natural_list,
         lambda a:type(a) is list and len(a)<=8 and all(type(s) is str and len(s)<=12 for s in a),
         lambda r:[r.choices(['red','blue','cat','bus','', 'x'],k=r.randrange(6))]),
    Case('fractional','Format finite numeric strings as reduced fractions or mixed numbers with one leading minus sign.',
         [['-1.5'],['1.25'],['-0.5'],['2']],fractional,
         lambda s:type(s) is str and bool(re.fullmatch(r'-?\d{1,3}(?:\.[0-9]{1,3})?',s)),
         lambda r:[str(r.randint(-120,120)/8)]),
)}
