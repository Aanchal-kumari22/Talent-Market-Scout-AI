"""Same execution contract for CLI and Streamlit."""
import uuid, json
from pathlib import Path
from langgraph.types import Command

def new_config():
    return {'configurable':{'thread_id':str(uuid.uuid4())},'recursion_limit':60,'max_concurrency':2}

def initial_state(request, review_plan=False, target=None, preferences=None):
    state={'request_text':request,'exchanges':[],'notes':[],'review_plan':review_plan,'preferences':preferences or {}}
    if target is not None: state['target_override']=target
    return state

def start(graph, request, config, review_plan=False, target=None, preferences=None):
    return graph.invoke(initial_state(request,review_plan,target,preferences),config=config)

def stream_run(graph, config, on_node, *, request=None, answer=None, review_plan=False, target=None, preferences=None):
    """Stream completed graph nodes, then read the canonical checkpoint state."""
    payload=initial_state(request,review_plan,target,preferences) if request is not None else Command(resume=answer)
    interrupts=()
    for update in graph.stream(payload,config=config,stream_mode='updates'):
        for node,value in update.items():
            if node=='__interrupt__': interrupts=value
            elif not node.startswith('__'): on_node(node,value or {})
    result=dict(graph.get_state(config).values)
    if interrupts: result['__interrupt__']=interrupts
    return result

def resume(graph, answer, config):
    return graph.invoke(Command(resume=answer),config=config)

def pending(result):
    interrupts=result.get('__interrupt__',())
    return interrupts[0].value if interrupts else None

def save_run(result, folder, include_private=False):
    if not result.get('brief'): raise ValueError('No completed brief to save.')
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    (folder/'brief.json').write_text(json.dumps(result['brief'],indent=2,ensure_ascii=False),encoding='utf-8')
    (folder/'brief.md').write_text(result['markdown'],encoding='utf-8')
    (folder/'questions.json').write_text(json.dumps(result.get('exchanges',[]),indent=2,ensure_ascii=False),encoding='utf-8')
    if include_private:
        # Raw job data intentionally excluded from public sample folders.
        private=Path('private_runs')/folder.name; private.mkdir(parents=True,exist_ok=True)
        (private/'evidence.json').write_text(json.dumps(result.get('relevant',[]),indent=2,ensure_ascii=False),encoding='utf-8')
