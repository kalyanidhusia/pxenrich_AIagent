#!/usr/bin/env python3
"""Offline figure generator for the frozen pxEnrich 58-record development experiment.

Reads only saved exports. Never reads reference labels or calls a model.
Every figure has an exact source table. Pending is not zero.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

MODELS = {
    "NRP": ["gpt-oss", "gemma", "qwen3", "deepseek-v4-flash", "glm-5"],
    "openai": ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.2-sol", "gpt-6.3-astra"],
    "anthropic": ["claude-sonnet-5-6", "claude-opus-5-6", "claude-fable-5-2"],
    "google": ["gemini-helium", "gemini-4-hydrogen"],
}
ORDER = [m for ms in MODELS.values() for m in ms]
PROVIDER = {m: p for p, ms in MODELS.items() for m in ms}
GROUP = {"NRP": "NRP", "openai": "commercial", "anthropic": "commercial", "google": "Gemini"}
ARMS = ["unguided", "guided"]
FIELDS = ["disease_context", "organism_context", "sample_type", "subtype",
          "er_status", "pr_status", "her2_status"]
SHORT = ["Disease", "Organism", "Specimen", "Subtype", "ER", "PR", "HER2"]
STATES = {"asserted", "mixed", "unknown", "abstained", "conflicting", "not_evaluable", "not_produced"}
ASSERT = {"asserted", "mixed"}
N = 58
NF = N * len(FIELDS)
ARM_COLOR = {"unguided": "#0072B2", "guided": "#009E73"}
ARM_LABEL = {"unguided": "Minimally guided", "guided": "Biologically guided"}
GRAY = "#D8DDE3"
PENDING = "#F0F1F3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none",
                     "axes.titleweight": "medium", "savefig.facecolor": "white"})


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def require(test, msg):
    if not test:
        raise ValueError(msg)


def boolean(s):
    v = s.astype(str).str.lower()
    require(v.isin(["true", "false"]).all(), "Invalid boolean column")
    return v.eq("true")


def number(s):
    return pd.to_numeric(s, errors="raise")


def ratio(n, d):
    return 100 * n / d if d else np.nan


def full_keys():
    return pd.DataFrame([(PROVIDER[m], m, a) for m in ORDER for a in ARMS],
                        columns=["provider", "model", "arm"])


class Export:
    def __init__(self, root, preview=False):
        self.root = Path(root)
        self.preview = preview
        self.inputs = {}
        self.manifest = {}
        if not preview:
            p = self.root / "manifest.json"
            self.manifest = json.loads(p.read_text())
            self.inputs[p.name] = sha(p)
            require(self.manifest.get("status") == "development_descriptive_only", "Not a development export")
            require(self.manifest.get("no_reference_labels_loaded") is True, "Unexpected reference-label state")
        st = self.read("run_status.tsv")
        require(set(st.group) == {"NRP", "commercial", "Gemini"} and len(st) == 3, "Unexpected groups")
        self.status = st.set_index("group").status.to_dict()
        expected = {"NRP": 580, "commercial": 812, "Gemini": 232}
        for row in st.itertuples():
            require(int(row.planned_requests) == expected[row.group] or
                    (row.group == "Gemini" and int(row.planned_requests) == 348 and row.status == "not_started"),
                    "Unexpected group request plan")
        self.original_status = st
        s = self.read("model_arm_summary.tsv")
        self.check_models(s)
        require(not s.duplicated(["model", "arm"]).any(), "Duplicate model/arm summary")
        counts = ["planned_requests", "not_run", "schema_valid_requests", "planned_fields",
                  "fields_with_claims", "not_produced", "claims", "nonverbatim_claims", "requests_with_usage"]
        for k in counts:
            s[k] = number(s[k])
            require((s[k].ge(0) & s[k].mod(1).eq(0)).all(), "Invalid count: " + k)
        require(s.planned_requests.eq(N).all() and s.planned_fields.eq(NF).all(), "Expected 58 × 7 per arm")
        require((s.schema_valid_requests <= N - s.not_run).all(), "Invalid request counts")
        require((s.fields_with_claims + s.not_produced <= NF).all(), "Invalid field counts")
        require((s.nonverbatim_claims <= s.claims).all(), "Invalid quote counts")
        require((s.requests_with_usage <= N - s.not_run).all(), "Invalid usage counts")
        self.summary = full_keys().merge(s, how="left", on=["provider", "model", "arm"])
        self.summary["group_status"] = self.summary.provider.map(GROUP).map(self.status)
        self.summary["final_arm"] = self.summary.planned_requests.notna() & self.summary.not_run.eq(0) & self.summary.group_status.eq("complete")
        self.summary["recorded_or_started"] = self.summary.planned_requests - self.summary.not_run
        self.summary["planned_requests"] = N
        self.summary["planned_fields"] = NF
        self.req = self.fields = self.claims = self.pairs = None
        if not preview:
            self.req = self.read("request_metrics.tsv")
            self.fields = self.read("field_decisions.tsv")
            self.claims = self.read("claim_evidence.tsv")
            self.check_detail()

    def read(self, name):
        p = self.root / name
        digest = sha(p)
        if not self.preview:
            require(self.manifest.get("files", {}).get(name) == digest, "Export hash mismatch: " + name)
        self.inputs[name] = digest
        return pd.read_csv(p, sep="\t", keep_default_na=False)

    @staticmethod
    def check_models(d):
        require(d.model.isin(ORDER).all() and d.arm.isin(ARMS).all(), "Unexpected model/arm; use the 14-model design")
        require(d.provider.eq(d.model.map(PROVIDER)).all(), "Provider/model mismatch")

    def check_detail(self):
        r, f, c = self.req, self.fields, self.claims
        for d in (r, f, c):
            self.check_models(d)
        rk = ["model", "arm", "accession"]
        fk = rk + ["field"]
        require(not r.duplicated(rk).any() and not f.duplicated(fk).any(), "Duplicate requests or fields")
        require(f.field.isin(FIELDS).all() and c.field.isin(FIELDS).all(), "Unexpected field")
        require(f.state.isin(STATES).all(), "Unexpected field state")
        require(r.accession.ne("CANARY_SYNTHETIC").all(), "Synthetic request in biological export")
        for k in ("schema_valid", "request_ok"):
            r[k] = boolean(r[k])
        c["quote_verbatim"] = boolean(c.quote_verbatim)
        require(r.groupby(["model", "arm"]).size().eq(N).all(), "Missing request rows in included arms")
        require(f.groupby(rk).size().eq(len(FIELDS)).all(), "Missing field rows")
        require(set(map(tuple, f[rk].drop_duplicates().to_numpy())) == set(map(tuple, r[rk].to_numpy())), "Field/request mismatch")
        require(r.groupby(["model", "arm"]).accession.apply(lambda x: frozenset(x)).nunique() == 1, "Unpaired accession sets")
        require(r.accession.nunique() == N, "Wrong frozen accession count")
        require(not (r.schema_valid & ~r.request_ok).any(), "Schema valid but request not OK")
        for name, group in r.groupby("group"):
            require(group.provider.map(GROUP).eq(name).all(), "Group/provider mismatch")
        claimed = f.loc[f.state.isin(ASSERT), fk]
        actual = c[fk].drop_duplicates()
        require(set(map(tuple, claimed.to_numpy())) == set(map(tuple, actual.to_numpy())), "Claim/field state mismatch")
        require(set(map(tuple, r[["model","arm"]].drop_duplicates().to_numpy())) ==
                set(map(tuple, self.summary.loc[self.summary.schema_valid_requests.notna(), ["model","arm"]].to_numpy())),
                "Summary and detail arm mismatch")
        for (m, a), rows in r.groupby(["model", "arm"]):
            ff = f[(f.model == m) & (f.arm == a)]
            cc = c[(c.model == m) & (c.arm == a)]
            s = self.summary[(self.summary.model == m) & (self.summary.arm == a)].iloc[0]
            observed = [int(rows.schema_valid.sum()), int((rows.outcome == "not_run").sum()),
                        int(ff.state.isin(ASSERT).sum()), int(ff.state.eq("not_produced").sum()), len(cc),
                        int((~cc.quote_verbatim).sum())]
            expected = [int(s[k]) for k in ["schema_valid_requests", "not_run", "fields_with_claims",
                                            "not_produced", "claims", "nonverbatim_claims"]]
            require(observed == expected, f"Summary/detail mismatch: {m} {a}")
        for k in ["latency_seconds", "input_tokens", "output_tokens_including_reported_thinking",
                  "estimated_cost_or_reserve_usd"]:
            r[k] = number(r[k].replace("", np.nan))
            require((r[k].dropna() >= 0).all(), "Negative metric: " + k)
        # Use the exact claim identity represented by the exporter; evidence basis and
        # wording can change without changing the asserted value/scope/entity.
        signatures = {k: tuple(sorted(zip(g.value, g.scope, g.entity))) for k, g in c.groupby(fk)}
        lookup = {tuple(row[k] for k in fk): (row.state, signatures.get(tuple(row[k] for k in fk), ()))
                  for _, row in f.iterrows()}
        pair_rows = []
        accessions = sorted(r.accession.unique())
        final = self.summary.groupby("model").final_arm.sum().eq(2)
        for m in ORDER:
            for acc in accessions:
                for field in FIELDS:
                    u = lookup.get((m, ARMS[0], acc, field))
                    g = lookup.get((m, ARMS[1], acc, field))
                    # Hide unfinished panels rather than reporting biased partial coverage.
                    available = bool(final[m]) and u is not None and g is not None and "not_produced" not in (u[0], g[0])
                    uu, gg = (int(u[0] in ASSERT), int(g[0] in ASSERT)) if available else (np.nan, np.nan)
                    if not final[m]:
                        transition = "pending"
                    elif not available:
                        transition = "unavailable"
                    elif not uu and gg:
                        transition = "new assertion"
                    elif uu and not gg:
                        transition = "withheld assertion"
                    elif uu and gg and u != g:
                        transition = "changed assertion"
                    elif not uu and not gg and u != g:
                        transition = "changed non-assertion"
                    else:
                        transition = "unchanged"
                    pair_rows.append(dict(model=m, accession=acc, field=field, available=available,
                                          unguided_assert=uu, guided_assert=gg, transition=transition,
                                          delta=gg-uu))
        self.pairs = pd.DataFrame(pair_rows)


class Figures:
    def __init__(self, out, data):
        self.out = Path(out)
        self.out.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.d = data
        self.records = []

    def save(self, stem, fig, table, note):
        table.to_csv(self.out / (stem + "_source.tsv"), sep="\t", index=False, na_rep="")
        for ext in ("png", "pdf", "svg"):
            fig.savefig(self.out / f"{stem}.{ext}", dpi=300, bbox_inches="tight", pad_inches=.18)
        plt.close(fig)
        self.records.append({"figure": stem, "note": note, "rows": len(table)})

    @staticmethod
    def axis(ax, title, xlabel, *, percent=False):
        ax.set_title(title, loc="left", fontsize=11, pad=10)
        ax.set_xlabel(xlabel)
        if percent:
            ax.set_xlim(0, 100)
        ax.grid(axis="x", alpha=.18)
        ax.set_axisbelow(True)

    @staticmethod
    def labels(ax):
        ax.set_yticks(np.arange(len(ORDER)), labels=ORDER)
        ax.set_ylim(len(ORDER)-.5, -.5)
        for tick in ax.get_yticklabels():
            if PROVIDER[tick.get_text()] == "google":
                tick.set_color("#666666")

    @staticmethod
    def pending(ax, y, label="Pending"):
        ax.text(.012, y, label, color="#777777", fontsize=8, va="center",
                transform=ax.get_yaxis_transform())

    def placeholder(self, stem, title, message, table=None):
        fig, ax = plt.subplots(figsize=(9, 3.2), layout="constrained")
        ax.axis("off")
        ax.text(.02, .85, title, fontsize=15, weight="bold", transform=ax.transAxes)
        ax.text(.02, .53, message, fontsize=11, color="#666666", wrap=True, transform=ax.transAxes)
        self.save(stem, fig, table if table is not None else pd.DataFrame([{"status": "pending", "reason": message}]), message)

    def coverage(self):
        s = self.d.summary.copy()
        s["assertion_pct_planned"] = np.where(s.final_arm, 100*s.fields_with_claims/NF, np.nan)
        s["missing_pct_planned"] = np.where(s.final_arm, 100*s.not_produced/NF, np.nan)
        s["assertion_pct_produced"] = np.where(s.final_arm & (NF-s.not_produced > 0), 100*s.fields_with_claims/(NF-s.not_produced), np.nan)
        s["produced_no_claim"] = np.where(s.final_arm, NF-s.not_produced-s.fields_with_claims, np.nan)
        fig, axes = plt.subplots(1, 3, figsize=(15, 7.5), layout="constrained", sharey=True)
        for ax, key, title in zip(axes, ["assertion_pct_planned","missing_pct_planned","assertion_pct_produced"],
                                  ["Assertions / planned fields", "Not produced / planned fields", "Assertions / produced fields"]):
            for i, m in enumerate(ORDER):
                for j, arm in enumerate(ARMS):
                    y = i + (-.17 if j == 0 else .17)
                    v = s.loc[(s.model==m)&(s.arm==arm), key].iloc[0]
                    if pd.isna(v):
                        self.pending(ax, y)
                    else:
                        ax.barh(y, v, height=.28, color=ARM_COLOR[arm])
                        ax.text(min(v+1, 94), y, f"{v:.1f}", va="center", fontsize=7)
            self.labels(ax); self.axis(ax, title, "%", percent=True)
        handles = [Patch(color=ARM_COLOR[a], label=ARM_LABEL[a]) for a in ARMS]
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.5,-.035), ncol=2, fontsize=8)
        fig.suptitle("Development extraction coverage (descriptive, not accuracy)", fontsize=15, weight="bold")
        self.save("S01_coverage", fig, s, "406 planned fields per model/arm. Produced-only coverage uses a different denominator; technical absence is not biological abstention.")

    def technical(self):
        s = self.d.summary.copy()
        s["schema_valid"] = s.schema_valid_requests
        s["recorded_nonvalid"] = s.recorded_or_started-s.schema_valid
        s["not_run_or_unexported"] = N-s.recorded_or_started.fillna(0)
        # Include request-level terminal categories in the source data when available.
        if self.d.req is not None:
            counts = self.d.req.groupby(["model","arm","outcome"]).size().unstack(fill_value=0).add_prefix("outcome_").reset_index()
            s = s.merge(counts, how="left", on=["model","arm"]).copy()
        fig, axes = plt.subplots(1,2,figsize=(12,7.5),layout="constrained",sharey=True)
        categories = [("schema_valid","#009E73","Schema valid"),("recorded_nonvalid","#D55E00","Recorded / started, not schema valid"),
                      ("not_run_or_unexported",GRAY,"Not run or not in export")]
        for ax,a in zip(axes, ARMS):
            for i,m in enumerate(ORDER):
                row=s[(s.model==m)&(s.arm==a)].iloc[0]
                if pd.isna(row.schema_valid):
                    self.pending(ax,i,"Pending / not exported");continue
                left=0
                for k,color,label in categories:
                    v=row[k]
                    if v>0:
                        ax.barh(i,v,left=left,height=.64,color=color)
                        if v>=5: ax.text(left+v/2,i,str(int(v)),ha="center",va="center",fontsize=8,color="white" if k!="not_run_or_unexported" else "#333333")
                    left+=v
            self.labels(ax); self.axis(ax,ARM_LABEL[a],"Requests (58 planned per arm)")
            ax.set_xlim(0,N)
        fig.legend(handles=[Patch(color=c,label=l) for _,c,l in categories],loc="lower center",bbox_to_anchor=(.5,-.035),ncol=3,fontsize=8)
        fig.suptitle("D. Technical completion and schema validity",fontsize=15,weight="bold")
        self.save("D_technical_outcomes",fig,s,"Full planned denominator: 58 per arm. Orange includes recorded technical failures, not incorrect biology. Unexported models remain blank.")

    def paired(self):
        if self.d.pairs is None:
            for stem,title in [("A_paired_field_change","A. Paired field-level change"),("B_accession_change","B. Accession-level change"),("C_paired_transitions","C. Paired transitions"),("S02_paired_disagreement","Paired disagreement")]:
                self.placeholder(stem,title,"Full field and claim export required; summary-only preview does not identify paired decisions.")
            return
        p=self.d.pairs
        records=[]
        for (m,f),g in p.groupby(["model","field"]):
            n=int(g.available.sum())
            pending=g.transition.eq("pending").all()
            records.append(dict(model=m,field=f,pairs_available=n,pairs_planned=N,pending=pending,
                                delta_pp=100*g.delta.mean() if n else np.nan,
                                disagreement_pct=ratio(int((~g.transition.isin(["unchanged","unavailable","pending"])).sum()),n)))
        h=pd.DataFrame(records)
        for key,title,stem,cmap in [("delta_pp","A. Change in assertion coverage (guided − minimally guided)","A_paired_field_change","RdBu"),
                                      ("disagreement_pct","Paired decision disagreement","S02_paired_disagreement","YlOrBr")]:
            a=h.pivot(index="model",columns="field",values=key).reindex(index=ORDER,columns=FIELDS).to_numpy(float)
            fig,ax=plt.subplots(figsize=(10,8),layout="constrained")
            cm=plt.get_cmap(cmap).copy();cm.set_bad(PENDING)
            kw={"norm":TwoSlopeNorm(vmin=-100,vcenter=0,vmax=100)} if key=="delta_pp" else {"vmin":0,"vmax":100}
            im=ax.imshow(np.ma.masked_invalid(a),cmap=cm,aspect="auto",**kw)
            for i,m in enumerate(ORDER):
                for j,f in enumerate(FIELDS):
                    r=h[(h.model==m)&(h.field==f)].iloc[0]
                    lab="—" if r.pending else (f"{a[i,j]:+.0f}\nn={r.pairs_available}" if key=="delta_pp" and r.pairs_available else
                         f"{a[i,j]:.0f}\nn={r.pairs_available}" if r.pairs_available else "n=0")
                    color="white" if np.isfinite(a[i,j]) and abs(a[i,j])>65 else "#222222"
                    ax.text(j,i,lab,ha="center",va="center",fontsize=8,color=color)
            ax.set_xticks(range(7),SHORT,rotation=30,ha="right");ax.set_yticks(range(len(ORDER)),ORDER)
            fig.colorbar(im,ax=ax,label="Percentage points" if key=="delta_pp" else "% of available pairs",shrink=.8)
            ax.set_title(title,loc="left",fontsize=13,pad=12)
            self.save(stem,fig,h,"Only jointly produced fields enter paired rates. Cell n is the number of accessions with both fields, out of 58. Dashes are pending; n=0 is undefined.")

        # Full seven-field complete-case accession differences, not pseudo-replicated fields.
        d=p.groupby(["model","accession"],as_index=False).agg(paired_fields=("available","sum"),delta_sum=("delta","sum"))
        d["delta_pp"]=np.where(d.paired_fields.eq(7),100*d.delta_sum/7,np.nan)
        fig,ax=plt.subplots(figsize=(11,7.5),layout="constrained")
        rng=np.random.default_rng(20270101)
        for i,m in enumerate(ORDER):
            vals=d[d.model.eq(m)].delta_pp.dropna().to_numpy()
            if len(vals):
                ax.scatter(vals,i+rng.uniform(-.17,.17,len(vals)),s=14,alpha=.45,color="#0072B2",edgecolors="none")
                ax.scatter(np.median(vals),i,marker="D",s=45,color="#222222",zorder=4)
            else:
                self.pending(ax,i,"Pending" if p[p.model.eq(m)].transition.eq("pending").all() else "No complete pairs")
            ax.text(1.01,i,f"{len(vals)}/58",transform=ax.get_yaxis_transform(),va="center",fontsize=8)
        self.labels(ax);ax.axvline(0,color="#555555",lw=1);ax.set_xlim(-105,105)
        self.axis(ax,"B. Within-accession change on all seven jointly produced fields","Percentage-point change in assertion fraction")
        self.save("B_accession_change",fig,d,"Each point is an accession with all seven fields produced under both prompts. Diamond = median. Right-hand n/58 exposes complete-case selection. No biological inference or significance test.")

        cats=["new assertion","withheld assertion","changed assertion","changed non-assertion","unchanged","unavailable"]
        palette=["#0072B2","#D55E00","#CC79A7","#E69F00","#009E73",GRAY]
        t=p.groupby(["model","transition"]).size().unstack(fill_value=0).reindex(index=ORDER,columns=cats+["pending"],fill_value=0).reset_index()
        fig,ax=plt.subplots(figsize=(12,8),layout="constrained")
        for i,r in t.iterrows():
            if r.pending:
                self.pending(ax,i);continue
            left=0
            for k,c in zip(cats,palette):
                v=r[k]
                ax.barh(i,v,left=left,color=c,height=.65)
                if v>=24:ax.text(left+v/2,i,str(v),ha="center",va="center",fontsize=8,color="#ffffff" if k in cats[:3]+["unchanged"] else "#333333")
                left+=v
        self.labels(ax); self.axis(ax,"C. Paired field transitions","Field pairs (406 planned per model)");ax.set_xlim(0,NF)
        fig.legend(handles=[Patch(color=c,label=k) for k,c in zip(cats,palette)],loc="lower center",bbox_to_anchor=(.5,-.035),fontsize=8,ncol=3)
        self.save("C_paired_transitions",fig,t,"New/withheld describe assertion presence, not correctness. Changed assertion compares state and value/scope/entity tuple; changed non-assertion compares state. Unavailable pairs remain visible.")

    def evidence(self):
        s=self.d.summary.copy()
        s["literal_quote_pct"]=np.where(s.final_arm & s.claims.gt(0),100*(s.claims-s.nonverbatim_claims)/s.claims,np.nan)
        fig,ax=plt.subplots(figsize=(10,7.5),layout="constrained")
        for i,m in enumerate(ORDER):
            for j,a in enumerate(ARMS):
                y=i+(-.17 if j==0 else .17);r=s[(s.model==m)&(s.arm==a)].iloc[0]
                if not r.final_arm:self.pending(ax,y);continue
                if not r.claims:self.pending(ax,y,"No claims");continue
                ax.scatter(r.literal_quote_pct,y,color=ARM_COLOR[a],s=27)
                ax.text(1.015,y,f"{int(r.claims-r.nonverbatim_claims)}/{int(r.claims)}",transform=ax.get_yaxis_transform(),va="center",fontsize=7)
        self.labels(ax);self.axis(ax,"S03. Claims with verbatim evidence quotes","% of emitted claims",percent=True)
        ax.set_xlim(0,102)
        fig.legend(handles=[Patch(color=ARM_COLOR[a],label=ARM_LABEL[a]) for a in ARMS],loc="lower center",bbox_to_anchor=(.5,-.035),ncol=2,fontsize=8)
        self.save("S03_evidence_quotes",fig,s,"Exact quote checks only. A literal quote can still be biologically irrelevant, unsupported or wrong-scope.")

    def resources(self):
        specs=[("latency_seconds","Latency (seconds)","S04_latency"),
               ("input_tokens","Input tokens","S05_input_tokens"),
               ("output_tokens_including_reported_thinking","Output tokens (including reported thinking)","S06_output_tokens")]
        if self.d.req is None:
            for _,title,stem in specs+[("cost","Estimated paid charges","S07_estimated_cost")]:
                self.placeholder(stem,title,"Request-level export required for distribution and accounting plots.")
            return
        r=self.d.req
        for key,title,stem in specs:
            rr=[];fig,ax=plt.subplots(figsize=(11,8),layout="constrained")
            for i,m in enumerate(ORDER):
                for j,a in enumerate(ARMS):
                    y=i+(-.17 if j==0 else .17)
                    final=self.d.summary.loc[(self.d.summary.model==m)&(self.d.summary.arm==a),"final_arm"].iloc[0]
                    x=r.loc[(r.model==m)&(r.arm==a)&r.request_ok,key].dropna().to_numpy() if final else np.array([])
                    q=np.percentile(x,[25,50,75]) if len(x) else [np.nan]*3
                    rr.append(dict(model=m,arm=a,n=len(x) if final else np.nan,planned=N,p25=q[0],median=q[1],p75=q[2]))
                    if len(x):
                        ax.plot([q[0],q[2]],[y,y],color=ARM_COLOR[a],lw=2)
                        ax.scatter(q[1],y,color=ARM_COLOR[a],s=24)
                    else:self.pending(ax,y,"Pending" if not final else "No reported values")
                    if final:ax.text(1.01,y,f"n={len(x)}",transform=ax.get_yaxis_transform(),va="center",fontsize=7)
            self.labels(ax);self.axis(ax,title,"Median and interquartile range; successful requests with reported values")
            ax.set_xlim(left=0)
            fig.legend(handles=[Patch(color=ARM_COLOR[a],label=ARM_LABEL[a]) for a in ARMS],loc="lower center",bbox_to_anchor=(.5,-.035),ncol=2,fontsize=8)
            self.save(stem,fig,pd.DataFrame(rr),"Successful requests only; reported usage varies by provider. Latency includes service/network effects, not isolated model speed. Nonfinal arms omitted.")
        rr=[];fig,ax=plt.subplots(figsize=(10,7.5),layout="constrained")
        for i,m in enumerate(ORDER):
            for j,a in enumerate(ARMS):
                y=i+(-.17 if j==0 else .17)
                final=self.d.summary.loc[(self.d.summary.model==m)&(self.d.summary.arm==a),"final_arm"].iloc[0]
                x=r.loc[(r.model==m)&(r.arm==a),"estimated_cost_or_reserve_usd"].dropna()
                paid=PROVIDER[m] in ("openai","anthropic")
                # A partial sum must not look like the cost of the entire arm.
                val=float(x.sum()) if final and paid and len(x)==N else np.nan
                rr.append(dict(model=m,arm=a,paid_estimate_or_reserve_usd=val,
                               accounted_rows=len(x) if final and paid else np.nan,planned=N))
                if np.isfinite(val):ax.barh(y,val,color=ARM_COLOR[a],height=.28)
                else:self.pending(ax,y,"No comparable billed estimate" if not paid else "Pending / incomplete accounting")
        self.labels(ax);self.axis(ax,"S07. Paid panel estimated charges or reserves","USD (model/arm total, 58 biological requests)")
        ax.set_xlim(left=0);fig.legend(handles=[Patch(color=ARM_COLOR[a],label=ARM_LABEL[a]) for a in ARMS],loc="lower center",bbox_to_anchor=(.5,-.035),ncol=2,fontsize=8)
        self.save("S07_estimated_cost",fig,pd.DataFrame(rr),"Only fully accounted paid arms are shown. Estimates/reservations are not invoices. NRP and free Gemini are not plotted as $0; pilots excluded.")

    def outcome_detail(self):
        if self.d.req is None:
            self.placeholder("S08_request_failure_anatomy","Request outcomes","Request-level export needed to distinguish truncation, transport, schema and other failures.")
            return
        r=self.d.req
        outcomes=sorted(r.outcome.unique())
        table=full_keys()
        counts=r.groupby(["model","arm","outcome"]).size().unstack(fill_value=0).reset_index()
        table=table.merge(counts,on=["model","arm"],how="left")
        fig,axes=plt.subplots(1,2,figsize=(max(12,len(outcomes)*1.7),8),layout="constrained",sharey=True)
        cmap=plt.get_cmap("Blues").copy();cmap.set_bad(PENDING)
        for ax,arm in zip(axes,ARMS):
            a=table[table.arm.eq(arm)].set_index("model").reindex(index=ORDER,columns=outcomes).to_numpy(float)
            im=ax.imshow(np.ma.masked_invalid(a),cmap=cmap,vmin=0,vmax=N,aspect="auto")
            for i in range(len(ORDER)):
                for j in range(len(outcomes)):
                    v=a[i,j]
                    ax.text(j,i,"—" if np.isnan(v) else str(int(v)),ha="center",va="center",
                            color="white" if v>35 else "#333333",fontsize=8)
            ax.set_xticks(range(len(outcomes)),[x.replace("_"," ") for x in outcomes],rotation=45,ha="right")
            ax.set_yticks(range(len(ORDER)),ORDER);ax.set_title(ARM_LABEL[arm])
        fig.colorbar(im,ax=axes,label="Request count",shrink=.75)
        fig.suptitle("S08. Recorded request outcome categories",fontsize=14,weight="bold")
        self.save("S08_request_failure_anatomy",fig,table,"Exporter outcome names; valid is schema-valid, not biological correctness. Unexported model rows are blank.")

    def synthetic(self, root):
        root=Path(root)
        if not (root/"synthetic_requests.tsv").is_file():
            self.placeholder("S09_synthetic_compatibility","Synthetic compatibility checks","No saved synthetic export supplied. These are never included in biological figures.")
            return
        path=root/"synthetic_requests.tsv"
        manifest=root/"manifest.json"
        if manifest.exists():
            m=json.loads(manifest.read_text())
            require(m.get("stage")=="synthetic_only" and m.get("plot_input_sha256")==sha(path),"Synthetic export hash mismatch")
            self.d.inputs["synthetic/manifest.json"]=sha(manifest)
        else:
            require(self.d.preview,"Synthetic export missing manifest")
        self.d.inputs["synthetic/synthetic_requests.tsv"]=sha(path)
        d=pd.read_csv(path,sep="\t",keep_default_na=False)
        # Neon was excluded from the final model selection; refuse to mix that pilot.
        self.d.check_models(d)
        require(d.accession.eq("CANARY_SYNTHETIC").all(),"Biological records in synthetic table")
        d["schema_valid"]=boolean(d.schema_valid)
        d["request_ok"]=boolean(d.request_ok)
        for k in ("input_tokens","output_tokens_including_reported_thinking","latency_seconds"):
            d[k]=number(d[k].replace("",np.nan))
        selected=d[d.schema_valid & d.request_ok].drop_duplicates(["model","arm"],keep="first")
        table=[]
        for m in ORDER:
            for a in ARMS:
                sub=d[(d.model==m)&(d.arm==a)]
                ok=selected[(selected.model==m)&(selected.arm==a)]
                table.append(dict(model=m,arm=a,attempts=len(sub) if len(sub) else np.nan,
                                  schema_valid=int(sub.schema_valid.sum()) if len(sub) else np.nan,
                                  tokens=(ok.iloc[0].input_tokens+ok.iloc[0].output_tokens_including_reported_thinking) if len(ok) else np.nan,
                                  latency=ok.iloc[0].latency_seconds if len(ok) else np.nan))
        t=pd.DataFrame(table)
        fig,axes=plt.subplots(1,3,figsize=(15,7.5),layout="constrained",sharey=True)
        for key,ax,title in zip(["schema_valid","tokens","latency"],axes,["Schema-valid / attempts","Tokens (one valid response)","Latency in seconds (one valid response)"]):
            for i,m in enumerate(ORDER):
                for j,a in enumerate(ARMS):
                    y=i+(-.17 if j==0 else .17); row=t[(t.model==m)&(t.arm==a)].iloc[0]
                    if pd.isna(row[key]):
                        self.pending(ax,y,"Not in pilot export" if pd.isna(row.attempts) else "No usable response")
                    elif key=="schema_valid":
                        ax.barh(y,row.attempts,color=GRAY,height=.28)
                        ax.barh(y,row.schema_valid,color=ARM_COLOR[a],height=.28)
                        ax.text(row.attempts+.04,y,f"{int(row.schema_valid)}/{int(row.attempts)}",va="center",fontsize=7)
                    else:ax.barh(y,row[key],color=ARM_COLOR[a],height=.28)
            self.labels(ax);self.axis(ax,title,"Count" if key=="schema_valid" else title.split(" (")[0])
            ax.set_xlim(left=0)
        axes[0].set_xlim(0,max(3,float(t.attempts.max())+.5) if t.attempts.notna().any() else 3)
        fig.legend(handles=[Patch(color=ARM_COLOR[a],label=ARM_LABEL[a]) for a in ARMS],loc="lower center",bbox_to_anchor=(.5,-.035),ncol=2,fontsize=8)
        fig.suptitle("S09. Synthetic connector compatibility — not biological extraction",fontsize=14,weight="bold")
        self.save("S09_synthetic_compatibility",fig,t,"Saved commercial/Google synthetic attempts; NRP canaries are not part of this export. Token/latency use first valid response per arm, not distributions. Failed attempts remain in counts.")

    def future(self):
        self.placeholder("P01_development_biological_score","Development biological scoring — pending",
                         "Wait for adjudication of the seven fields, including PR. No held/disputed reference converted to negative; no accuracy inferred from assertion or quote rates.")
        for stem,title,reason in [
            ("I_A_risk_recall","Independent A. Risk vs supported-claim recall","30 planned primary human accessions; evaluable claim denominator and accession-cluster intervals required. Undefined risk remains undefined."),
            ("I_B_paired_risk","Independent B. Paired risk difference vs rule v0.2","Await locked comparator set, same-source results and approved scorer; paired accession bootstrap, not pooled field-level resampling."),
            ("I_C_error_anatomy","Independent C. Claim error anatomy by field","Await adjudicated unsupported/wrong-scope claim counts and denominators; technical missingness separate."),
            ("I_D_negative_controls","Independent D. Negative controls","10 planned controls; hit/no-hit/incomplete distinct. No biological no-hit assigned to missing results.")]:
            self.placeholder(stem,title,reason)

    def finalize(self):
        metadata={"created_utc":datetime.now(timezone.utc).isoformat(),"experiment":"development_58_paired_14",
                  "summary_preview":self.d.preview,"input_sha256":self.d.inputs,
                  "script_sha256":sha(__file__),"models":MODELS,"arms":ARMS,"fields":FIELDS,
                  "counts":{"planned_requests":1624,"planned_fields":11368},
                  "reference_scores_computed":False,"python":platform.python_version(),"matplotlib":matplotlib.__version__,
                  "pandas":pd.__version__,"numpy":np.__version__,"figures":self.records}
        pd.DataFrame(self.records).to_csv(self.out/"figure_index.tsv",sep="\t",index=False)
        metadata["output_sha256"]={p.name:sha(p) for p in sorted(self.out.iterdir()) if p.is_file()}
        (self.out/"figure_manifest.json").write_text(json.dumps(metadata,indent=2)+"\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--export",type=Path,required=True,help="Saved export /development directory")
    p.add_argument("--out",type=Path,required=True,help="New figure folder, must not exist")
    p.add_argument("--synthetic",type=Path,help="Saved synthetic export directory; defaults to sibling synthetic/")
    p.add_argument("--summary-preview",action="store_true",help="Explicitly unverified summary-only preview; not for manuscript")
    a=p.parse_args()
    d=Export(a.export,a.summary_preview);f=Figures(a.out,d)
    f.technical();f.coverage();f.paired();f.evidence();f.resources();f.outcome_detail();f.synthetic(a.synthetic or a.export.parent/"synthetic");f.future();f.finalize()
    print(f"Saved {len(f.records)} figure sets to {a.out}")
    print("No inference or reference scoring performed.")


if __name__=="__main__":
    main()
