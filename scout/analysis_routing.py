"""Separate the assessment's 200-posting rule from graph and UI code."""
PARALLEL_THRESHOLD = 200
BATCH_SIZE = 15


def analysis_mode(total, pending):
    """Only fan out when the accumulated unique sample exceeds 200."""
    if pending == 0:
        return 'skip'
    if total <= PARALLEL_THRESHOLD:
        return 'direct'
    return 'parallel'


def chunks(items):
    return [items[i:i+BATCH_SIZE] for i in range(0, len(items), BATCH_SIZE)]
