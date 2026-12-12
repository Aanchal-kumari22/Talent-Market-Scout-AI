"""One retry for invalid schema outputs; callers choose honest fallbacks."""
def structured(model, schema, system, payload):
    from langchain_core.messages import SystemMessage, HumanMessage
    import json
    messages = [SystemMessage(content=system), HumanMessage(content=json.dumps(payload, ensure_ascii=False))]
    for attempt in range(2):
        try:
            result = model.with_structured_output(schema, method='function_calling').invoke(messages)
            return schema.model_validate(result)
        except Exception:
            if attempt == 1:
                raise RuntimeError(f'{schema.__name__}: model output unavailable or invalid') from None
    raise AssertionError('unreachable')
