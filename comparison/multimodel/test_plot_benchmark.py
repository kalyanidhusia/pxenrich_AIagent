"""Artificial records only; no API calls, eligibility labels or real PXD IDs."""
import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd
import plot_benchmark as p


def fixture(root, include_google=False):
    root.mkdir()
    requests, fields, claims = [], [], []
    for model in p.ORDER if include_google else p.ORDER[:-2]:
        provider = p.PROVIDER[model]
        for arm in p.ARMS:
            for i in range(p.N):
                accession = f"ARTIFICIAL_{i:02d}"
                valid = i != 0
                requests.append(dict(group=p.GROUP[provider],provider=provider,model=model,arm=arm,
                                     accession=accession,outcome="valid" if valid else "truncated_or_incomplete",
                                     schema_valid=valid,request_ok=True,latency_seconds=i+1,
                                     input_tokens=100+i,output_tokens_including_reported_thinking=200+i,
                                     estimated_cost_or_reserve_usd=.001 if provider in ("openai","anthropic") else ""))
                for j,field in enumerate(p.FIELDS):
                    state = "not_produced" if i==0 else ("asserted" if (i+j+(arm=="guided"))%3==0 else "unknown")
                    f=dict(provider=provider,model=model,arm=arm,accession=accession,field=field,state=state,
                           request_outcome="valid" if valid else "truncated_or_incomplete")
                    fields.append(f)
                    if state=="asserted":
                        claims.append(dict(**f,quote_verbatim=i!=1,value="artificial-value",scope="dataset",
                                           entity="",basis="explicit",source_field="description",evidence_quote="synthetic"))
    r,f,c=[pd.DataFrame(x) for x in (requests,fields,claims)]
    summary=[]
    for (provider,model,arm),rr in r.groupby(["provider","model","arm"]):
        ff=f[(f.model==model)&(f.arm==arm)]; cc=c[(c.model==model)&(c.arm==arm)]
        summary.append(dict(provider=provider,model=model,arm=arm,planned_requests=58,not_run=0,
            schema_valid_requests=int(rr.schema_valid.sum()),planned_fields=406,
            fields_with_claims=int(ff.state.isin(p.ASSERT).sum()),not_produced=int(ff.state.eq("not_produced").sum()),
            claims=len(cc),nonverbatim_claims=int((~cc.quote_verbatim).sum()),requests_with_usage=58))
    status=pd.DataFrame([dict(group=g,status="complete" if g!="Gemini" or include_google else "not_started",
                              planned_requests=n,included=(g!="Gemini" or include_google),
                              recorded_manifest=n if g!="Gemini" or include_google else 0,updated_utc="")
                         for g,n in [("NRP",580),("commercial",812),("Gemini",232)]])
    tables={"request_metrics.tsv":r,"field_decisions.tsv":f,"claim_evidence.tsv":c,
            "model_arm_summary.tsv":pd.DataFrame(summary),"run_status.tsv":status}
    for name,df in tables.items():df.to_csv(root/name,sep="\t",index=False)
    refresh_manifest(root)


def refresh_manifest(root):
    (root/"manifest.json").write_text(json.dumps({
        "status":"development_descriptive_only","no_reference_labels_loaded":True,
        "files":{x.name:p.sha(x) for x in root.glob("*.tsv")}}))


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"development"
        fixture(self.root)

    def test_pending_not_zero(self):
        d=p.Export(self.root)
        pending=d.summary[d.summary.provider.eq("google")]
        self.assertEqual(len(pending),4)
        self.assertTrue(pending.fields_with_claims.isna().all())
        self.assertTrue(d.pairs[d.pairs.model.isin(p.MODELS["google"])].transition.eq("pending").all())

    def test_pair_denominators_and_transitions(self):
        d=p.Export(self.root)
        a=d.pairs[d.pairs.model.eq("gpt-oss")]
        self.assertEqual(len(a),406)
        self.assertEqual(int(a.available.sum()),399)
        self.assertEqual(int(a.transition.eq("unavailable").sum()),7)
        self.assertIn("new assertion",set(a.transition))
        self.assertIn("withheld assertion",set(a.transition))

    def test_full14(self):
        root=Path(self.temp.name)/"all14"
        fixture(root,include_google=True)
        d=p.Export(root)
        self.assertEqual(len(d.req),1624)
        self.assertEqual(len(d.fields),11368)
        self.assertTrue(d.summary.final_arm.all())

    def test_hash_guard(self):
        with (self.root/"request_metrics.tsv").open("a") as f:f.write("\n")
        with self.assertRaisesRegex(ValueError,"hash mismatch"):p.Export(self.root)

    def test_duplicate_guard_even_with_new_hash(self):
        f=self.root/"request_metrics.tsv"
        d=pd.read_csv(f,sep="\t");pd.concat([d,d.iloc[:1]]).to_csv(f,sep="\t",index=False)
        refresh_manifest(self.root)
        with self.assertRaisesRegex(ValueError,"Duplicate"):p.Export(self.root)

    def test_legacy_plan_pending_and_no_overwrite(self):
        f=self.root/"run_status.tsv";d=pd.read_csv(f,sep="\t")
        d.loc[d.group.eq("Gemini"),"planned_requests"]=348;d.to_csv(f,sep="\t",index=False)
        refresh_manifest(self.root)
        data=p.Export(self.root)
        out=Path(self.temp.name)/"new"
        p.Figures(out,data)
        with self.assertRaises(FileExistsError):p.Figures(out,data)

    def test_render_all(self):
        data=p.Export(self.root);out=Path(self.temp.name)/"figs";f=p.Figures(out,data)
        f.technical();f.coverage();f.paired();f.evidence();f.resources();f.outcome_detail()
        f.synthetic(self.root.parent/"synthetic");f.future();f.finalize()
        self.assertEqual(len(f.records),18)
        for record in f.records:
            for suffix in (".png",".pdf",".svg","_source.tsv"):
                self.assertTrue((out/(record["figure"]+suffix)).is_file())
        manifest=json.loads((out/"figure_manifest.json").read_text())
        self.assertFalse(manifest["reference_scores_computed"])
        self.assertTrue(all(p.sha(out/name)==digest for name,digest in manifest["output_sha256"].items()))


if __name__=="__main__":unittest.main()
