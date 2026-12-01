p="doab_patched/doab_eval.py"; s=open(p).read()
a='''        if m == "wiped_with":
            deferred = sorted(set(deferred) | {"sweep"})  # a sweep over the run: Level 2
'''
b=a+'''        if args.get("metric") == "directed_hausdorff_contact_coverage":
            # a contact TRACE built over the run (the tip scribing a line), scored against target polylines: history,
            # Level 2 (GX011062 2026-11-13; before, the trace args were dropped and an instantaneous point-to-origin
            # distance was judged, which contradicts the same task's withdraw check)
            deferred = sorted(set(deferred) | {"contact_trace"})
'''
c='''        op, target = check.get("op"), check.get("value")
        self._units = check.get("units")
'''
d='''        if "contact_trace" in deferred:
            return {"value": None, "pass": None, "detail": {"history_deferred": deferred,
                                                            "metric": "directed_hausdorff_contact_coverage (Level 2)"}}
'''+c
assert s.count(a)==1 and s.count(c)==1
s=s.replace(a,b).replace(c,d); open(p,"w").write(s); print("patched")
