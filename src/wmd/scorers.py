"""Simple legal-input paths; image-change score is an engineering diagnostic only."""
class ImageChangeDiagnosticScorer:
    """Mean absolute RGB change, NOT task progress, success or a proposed method."""
    def score(self, legal_evidence):
        import numpy as np
        scores=[]
        for e in legal_evidence:
            if set(e)!={'current_images','future_images','instruction'}:raise ValueError('Unknown/private scorer input')
            a,b=np.asarray(e['current_images']),np.asarray(e['future_images'])
            if a.shape!=(3,224,224,3) or b.shape!=a.shape or a.dtype!=np.uint8 or b.dtype!=np.uint8 or not isinstance(e['instruction'],str):raise ValueError('Invalid image evidence')
            scores.append(float(np.abs(a.astype(np.float64)-b).mean()/255))
        return scores

class NativeValueScorer:
    """Declared model-value arm, distinct from an image-only evaluator."""
    def score(self, legal_evidence):
        import math
        result=[]
        for e in legal_evidence:
            if set(e)!={'value'} or type(e['value']) not in (float,int) or not math.isfinite(e['value']) or not 0<=e['value']<=1:raise ValueError('Invalid native value')
            result.append(float(e['value']))
        return result
