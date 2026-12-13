"""Native argument schemas derived from a registered function and its public examples."""
import ast


def argument_fields(source,name,public):
    fn=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==name)
    fields={}
    for i,arg in enumerate(fn.args.args):
        example=public[0][i]
        if isinstance(example,list):
            schema=dict(type='array',items=dict(type='integer'),maxItems=8)
        elif isinstance(example,str):
            schema=dict(type='string',maxLength=64)
        else:
            schema=dict(type='integer')
        fields[arg.arg]=schema
    return fields


def typed_probes(model,source,task,context):
    fields=argument_fields(source,task.name,task.public)
    entry=dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
    reply=model.ask('tester','Write new test inputs for this function. Use the named argument fields in each case.',
                    context,128,fields={'cases':dict(type='array',items=entry,maxItems=4)})
    cases=reply.get('cases',[])
    if not isinstance(cases,list):
        return []
    return [[case[k] for k in fields] for case in cases[:4]
            if isinstance(case,dict) and case.keys()==fields.keys()]
