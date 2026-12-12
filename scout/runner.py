"""Same execution contract for CLI and Streamlit."""
import uuid, json
from pathlib import Path
from langgraph.types import Command

def new_config():
    return {'configurable':{'thread_id':str(uuid.uuid4())},'recursion_limit':40}

def start(graph, request, config):
    return graph.invoke({'request_text':request,'exchanges':[],'notes':[]},config=config)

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
