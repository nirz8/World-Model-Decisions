"""Frozen legal history reference; no object state, contact labels or future input."""
import math

def select(commands,positions):
    if len(commands)!=16 or len(positions)!=3 or any(len(a)!=7 for a in commands) or any(len(p)!=3 for p in positions):raise ValueError('Expected16 issued7D commands and three legal3D hand positions')
    if not all(math.isfinite(x) for row in [*commands,*positions] for x in row):raise ValueError('Nonfinite history')
    norms=sorted(math.sqrt(sum(x*x for x in a[:3])) for a in commands);median=(norms[7]+norms[8])/2
    span=max(math.dist(a,b) for a in positions for b in positions);blocked=median>=.1 and span<=.002
    return {'plan':'lower15' if blocked else 'inward30','median_translation_command_norm':median,'legal_hand_span_m':span,'blocked':blocked}
