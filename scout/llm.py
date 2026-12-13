"""Structured output: retry malformed output, then optional alternate Groq model."""
import os
import json
from langchain_core.messages import SystemMessage, HumanMessage


def structured(model, schema, system, payload):
    messages=[SystemMessage(content=system), HumanMessage(content=json.dumps(payload,ensure_ascii=False))]
    for attempt in range(2):
        try:
            result=model.with_structured_output(schema,method='function_calling').invoke(messages)
            return schema.model_validate(result)
        except Exception:
            # Never include raw provider exceptions: they can contain sensitive data.
            pass
    fallback=os.getenv('GROQ_FALLBACK_MODEL','').strip()
    if fallback and type(model).__module__.startswith('langchain_groq'):
        try:
            from langchain_groq import ChatGroq
            alternate=ChatGroq(model=fallback,temperature=0,max_retries=1,timeout=45)
            return schema.model_validate(alternate.with_structured_output(schema,method='function_calling').invoke(messages))
        except Exception:
            pass
    raise RuntimeError(f'{schema.__name__}: model output unavailable or invalid') from None
