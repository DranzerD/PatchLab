"""Small deterministic benchmark domains and independent host-side oracles."""
from dataclasses import dataclass
from itertools import combinations, permutations
from math import comb, isqrt
import json
import random


def factors(n):
    result=[]
    for d in range(2,n+1):
        while n % d == 0:
            result.append(d)
            n//=d
    return result


def edit_distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]


def change(coins,total):
    counts=[1]+[0]*total
    for coin in coins:
        for n in range(coin,total+1):
            counts[n]+=counts[n-coin]
    return counts[total]


def base(n,b):
    digits=[]
    while n:
        n,r=divmod(n,b)
        digits.append('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'[r])
    return ''.join(reversed(digits))


def subsets(a):
    return [list(v) for k in range(len(a)+1) for v in combinations(a,k)]


def longest_increasing(a):
    return max(len(s) for s in subsets(a) if all(x<y for x,y in zip(s,s[1:])))


def next_perm(a):
    return list(min(p for p in permutations(a) if p>tuple(a)))


def first(a,x):
    return a.index(x) if x in a else -1


def integer(x):
    return type(x) is int


def array(x):
    return isinstance(x,list) and len(x)<=8 and all(integer(n) and -12<=n<=12 for n in x)


def key(args):
    return json.dumps(args,separators=(',',':'),ensure_ascii=True)


@dataclass(frozen=True)
class Algorithm:
    name: str
    category: str
    contract: str
    public: list
    oracle: object
    domain: str

    def valid(self,args):
        if not isinstance(args,list):
            return False
        d=self.domain
        if d=='words':
            return len(args)==2 and all(isinstance(s,str) and len(s)<=6 for s in args)
        if d in ('factor','sieve','pascal'):
            return len(args)==1 and integer(args[0]) and 1<=args[0]<={'factor':100,'sieve':80,'pascal':12}[d]
        if d=='base':
            return len(args)==2 and all(integer(x) for x in args) and 1<=args[0]<=512 and 2<=args[1]<=36
        if not args or not array(args[0]):
            return False
        a=args[0]
        if d in ('search','kth','bucket','coins'):
            if len(args)!=2 or not integer(args[1]):
                return False
            x=args[1]
            if d=='search':
                return sorted(a)==a and -16<=x<=16
            if d=='kth':
                return 0<=x<len(a)
            if d=='bucket':
                return 1<=x<=16 and all(0<=n<x for n in a)
            return 0<=x<=12 and len(set(a))==len(a) and all(n>0 for n in a)
        if len(args)!=1:
            return False
        if d in ('unique','perm','set'):
            if len(set(a))!=len(a):
                return False
            if d=='perm':
                return len(a)<=6 and a!=sorted(a,reverse=True)
            if d=='set':
                return len(a)<=5
        return True

    def heldout(self,seed):
        rng=random.Random(str(seed)+'/'+self.name)
        pool={}
        for _ in range(3000):
            d=self.domain
            a=[rng.randint(-4,4) for _ in range(rng.randrange(7))]
            args=[a]
            if d=='words':
                args=[''.join(rng.choices('abc',k=rng.randrange(6))) for _ in range(2)]
            elif d in ('factor','sieve','pascal'):
                args=[rng.randint(1,{'factor':100,'sieve':80,'pascal':12}[d])]
            elif d=='base':
                args=[rng.randint(1,512),rng.randint(2,36)]
            elif d=='bucket':
                args=[[abs(n) for n in a],5]
            elif d=='search':
                args=[sorted(a),rng.randint(-5,5)]
            elif d=='kth' and a:
                args=[a,rng.randrange(len(a))]
            elif d=='coins':
                args=[sorted(set(abs(n)+1 for n in a)),rng.randint(0,12)]
            if self.valid(args) and args not in self.public:
                pool[key(args)]=args
            if len(pool)>=32:
                break
        return list(pool.values())

    def matches(self,args,actual,expected):
        # Equality through JSON preserves nested integer vs Boolean types.
        if self.name=='find_in_sorted':
            a,x=args
            return integer(actual) and (actual==-1 if expected==-1 else 0<=actual<len(a) and a[actual]==x)
        if self.name=='powerset':
            if not isinstance(actual,list) or any(not array(s) for s in actual):
                return False
            return sorted(sorted(s) for s in actual)==sorted(sorted(s) for s in expected)
        return key(actual)==key(expected)


ALGORITHMS={t.name:t for t in (
    Algorithm('bucketsort','sorting','sort nonnegative integer array with exclusive upper bound k',[[[2,0,2],3],[[],3],[[1,0],2]],lambda a,k:sorted(a),'bucket'),
    Algorithm('find_first_in_sorted','search','first matching index in sorted array or -1',[[[],1],[[1,1,3],1],[[2,4],3]],first,'search'),
    Algorithm('find_in_sorted','search','any matching index in sorted array or -1',[[[],1],[[1,3],5],[[1,1,2],1]],first,'search'),
    Algorithm('get_factors','numeric','sorted prime factors with multiplicity for positive n',[[1],[7],[12]],factors,'factor'),
    Algorithm('kth','selection','zero-based kth smallest array value',[[[1,3,2],2],[[2,1],0],[[5],0]],lambda a,k:sorted(a)[k],'kth'),
    Algorithm('lcs_length','sequence','length of longest common contiguous substring',[['ab','ab'],['','a'],['aa','a']],lambda a,b:max([0]+[j-i for i in range(len(a)) for j in range(i+1,len(a)+1) if a[i:j] in b]),'words'),
    Algorithm('levenshtein','sequence','minimum single-character insertion/deletion/substitution distance',[['ab','ab'],['','a'],['a','b']],edit_distance,'words'),
    Algorithm('lis','sequence','length of longest strictly increasing subsequence of distinct integers',[[[4,1,5,3,7,6,2]],[[]],[[1,2,3]],[[1,2,3,0]]],longest_increasing,'unique'),
    Algorithm('max_sublist_sum','sequence','maximum contiguous slice sum, allowing empty slice',[[[-5,3,4]],[[]],[[1,-2,4]]],lambda a:max(sum(a[i:j]) for i in range(len(a)+1) for j in range(i,len(a)+1)),'array'),
    Algorithm('mergesort','sorting','return array in ascending order',[[[]],[[3]],[[2,1,2]]],sorted,'array'),
    Algorithm('next_permutation','combinatorial','next lexicographic permutation of distinct integers; input has a successor',[[[1,2]],[[1,3,2]],[[2,1,3]]],next_perm,'perm'),
    Algorithm('pascal','numeric','first n rows of Pascal triangle starting with [1]',[[1],[3],[5]],lambda n:[[comb(i,j) for j in range(i+1)] for i in range(n)],'pascal'),
    Algorithm('possible_change','combinatorial','count combinations making total using unlimited positive distinct denominations',[[[1,2],3],[[2],0],[[],2]],change,'coins'),
    Algorithm('powerset','combinatorial','all subsets of distinct integers exactly once, order irrelevant',[[[]],[[1]],[[2,1]]],subsets,'set'),
    Algorithm('quicksort','sorting','return array in ascending order preserving duplicates',[[[]],[[2,1,2]],[[3,2,1]]],sorted,'array'),
    Algorithm('sieve','numeric','primes up to positive bound inclusive',[[1],[2],[10]],lambda n:[p for p in range(2,n+1) if all(p%d for d in range(2,isqrt(p)+1))],'sieve'),
    Algorithm('to_base','numeric','represent positive integer in base 2 through 36 using uppercase digits',[[31,16],[1,2],[12,10]],base,'base'),
)}
