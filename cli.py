"""Run in terminal; sample mode exports the actual API-backed reports."""
import argparse
from scout.config import missing_keys
from scout.graph import build_graph
from scout.preferences import load_preferences
from scout.runner import new_config,start,resume,pending,save_run

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--request'); parser.add_argument('--output',default='private_runs/latest'); parser.add_argument('--private-evidence',action='store_true'); parser.add_argument('--review-plan',action='store_true'); parser.add_argument('--use-preferences',action='store_true'); parser.add_argument('--target',type=int,choices=range(10,301),metavar='10-300'); args=parser.parse_args()
    missing=missing_keys()
    if missing: parser.error('Set these in .env: '+', '.join(missing))
    request=args.request or input('Hiring request: ')
    prefs=load_preferences() if args.use_preferences else {}
    graph=build_graph(); config=new_config(); result=start(graph,request,config,review_plan=args.review_plan or prefs.get('review_plan',False),target=args.target or prefs.get('target'),preferences=prefs)
    while question:=pending(result):
        if question['type']=='plan_approval':
            print('\nProposed plan:',question['plan'])
            action='approve' if input('Approve plan? [y/N]: ').strip().lower()=='y' else 'cancel'
            result=resume(graph,{'action':action},config); continue
        print('\nClarification required:')
        for i,q in enumerate(question['questions'],1): print(f'{i}. {q}')
        answer=input('Answer all questions in one message: ')
        result=resume(graph,answer,config)
    if result.get('brief'):
        save_run(result,args.output,args.private_evidence); print(result['markdown']); print('Saved to:',args.output)
    else:
        print('Run ended without a brief:',result.get('notes',[]))
        raise SystemExit(1)

if __name__=='__main__': main()
