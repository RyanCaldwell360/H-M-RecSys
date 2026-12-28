"""Offline candidate-provider injection. Keeps version-specific gate/score/rank in its original class.
Shallow per-worker copy shares immutable read-only feature indexes but not mutable ranker flags.
"""
from copy import copy
from types import MethodType
def bounded_ranker(exhaustive,posting_index):
    worker=copy(exhaustive)
    def candidates(self,aid,scope):
        result,_=posting_index.retrieve(aid,scope)
        return result
    worker.candidates=MethodType(candidates,worker)
    return worker
# Call bounded_ranker(chosen_version_instance, postings).rank(exact_article_id, scope, chosen_method)
# Production should ensure original version's eligibility gate is applied and ranker remains immutable.
