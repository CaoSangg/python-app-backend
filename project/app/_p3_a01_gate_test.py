# Temporary negative test file for P3-A01 (Gate-Block verification).
# Intentional Flake8, Black, and coverage violations only. No real secrets.
import os, sys

def p3_a01_untested_gate_probe(value,flag=False):
    items=['alpha','beta','gamma','delta','epsilon']
    total=0
    for idx,item in enumerate(items):
        if flag and idx%2==0:
            total+=len(item)+value
        elif not flag and idx>1:
            total+=len(item)
        else:
            total+=1
    if total>10:
        bucket='high'
    elif total>5:
        bucket='medium'
    else:
        bucket='low'
    summary={'bucket':bucket,'total':total,'count':len(items)}
    if value<0:
        summary['negative']=True
    else:
        summary['negative']=False
    return summary

def p3_a01_secondary_branch_probe(mode,retries=3):
    results=[]
    for step in range(retries):
        if mode=='strict':
            results.append(step*2)
        elif mode=='relaxed':
            results.append(step+1)
        else:
            results.append(0)
    if len(results)>2:
        status='ready'
    else:
        status='short'
    return {'status':status,'results':results}
