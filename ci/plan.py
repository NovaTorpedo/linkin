"""Works out the render matrix. plan.py test [ids|all] | plan.py final"""
import sys,json,os; sys.path.insert(0,'film'); import timeline as T
m=sys.argv[1]; J=[]
if m=='test':
    want=open('ci/test.trigger').read().split()[1:] if os.path.exists('ci/test.trigger') else []
    for s in T.table():
        if not want or 'all' in want or any(s['id'].startswith(w) for w in want):
            n=s['frames']; J.append(dict(id=s['id'],a=max(1,n//8),b=n,step=max(1,n//4)))
else:
    w=dict(city=1.3,angie=1.,bath=1.,wendy=1.4); tot=sum(s['frames']*w[s['set']] for s in T.table()); size=tot/58
    for s in T.table():
        n=s['frames']; k=max(1,round(n*w[s['set']]/size)); e=[round(i*n/k) for i in range(k+1)]
        J+=[dict(id=s['id'],a=e[i]+1,b=e[i+1],step=1) for i in range(k)]
print('matrix='+json.dumps({'include':J}))
