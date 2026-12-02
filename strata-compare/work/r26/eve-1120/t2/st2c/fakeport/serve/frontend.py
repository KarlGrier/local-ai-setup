# the selftest's stand-in parser: every call is taken as text (a quote misjudgement) - S1 of the rule review 11-20
def openai_to_messages(body):
    return [], [dict(name=(t.get('function') or t).get('name')) for t in body.get('tools') or []], {}
class OutputParser:
    def __init__(self, thinking=True, tools=None, stream_tools=True, recover=True, declared_only=False, deferred=False):
        self.state, self.buf, self.pending = 'text', '', []
    def feed(self, s):
        return []
    def finish(self, reason=None):
        return []
