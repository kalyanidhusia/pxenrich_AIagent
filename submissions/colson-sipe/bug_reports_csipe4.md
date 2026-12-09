### BUG-csipe4-01
- accession: PXD047189
- field: disease_context
- engine_said: "asserted: breast cancer"
- my_label: "unknown"
- my_evidence_quote: "To this end, we overexpressed HA-tagged RAI2 in HEK293T cells and performed co-immune precipitation."
- source_step: 5
- why_the_engine_is_wrong: "The engine treats a breast cancer mention in the title or description as evidence about the deposited samples. The paper identifies HEK293T cells for the proteomics experiment, while the breast cancer patient results come from a separate analysis."
- suggested_rule_fix (optional): "Require disease wording tied to the analyzed material before asserting disease_context from the title or description."

### BUG-csipe4-02
- accession: PXD047189
- field: organism_context
- engine_said: "asserted: human (sample source not detailed)"
- my_label: "asserted: HEK293T"
- my_evidence_quote: "To this end, we overexpressed HA-tagged RAI2 in HEK293T cells and performed co-immune precipitation."
- source_step: 5
- why_the_engine_is_wrong: "The engine correctly identifies the species but misses the more specific cell line."
- suggested_rule_fix (optional): "Use the cell line when the paper's proteomics section lists it as the model analyzed."

### BUG-csipe4-03
- accession: PXD047189
- field: sample_type
- engine_said: "unknown"
- my_label: "asserted: cell line"
- my_evidence_quote: "293T (ATTC #CRL-3216) cells were cultured under standard conditions."
- source_step: 5
- why_the_engine_is_wrong: "The cell culture section describes 293T cells and the proteomics results section identifies HEK293T as the cells used for spectrometry. These prove the sample_type."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-04
- accession: PXD053158
- field: er_status
- engine_said: "unknown"
- my_label: "abstained"
- my_evidence_quote: "from luminal-A breast cancer (LABC) and triple-negative breast cancer (TNBC) patients"
- source_step: 5
- why_the_engine_is_wrong: "The paper identifies the cancer subtypes from the patients. The labels are relevant but they don't identify an er_status."
- suggested_rule_fix (optional): "Recognize donor subtype evidence as a reason for abstention when it is tied to the analyzed material and an explicit ER status is missing."

### BUG-csipe4-05
- accession: PXD053158
- field: her2_status
- engine_said: "unknown"
- my_label: "abstained"
- my_evidence_quote: "from luminal-A breast cancer (LABC) and triple-negative breast cancer (TNBC) patients"
- source_step: 5
- why_the_engine_is_wrong: "The paper identifies the cancer subtypes from the patients. The labels are relevant but they don't identify an her2_status."
- suggested_rule_fix (optional): "Recognize donor subtype evidence as a reason for abstention when it is tied to the analyzed material and an explicit HER2 status is missing."

### BUG-csipe4-06
- accession: PXD053158
- field: sample_type
- engine_said: "asserted: extracellular vesicles (extracellular-vesicle fraction)"
- my_label: "mixed: mammary gland tissue, intestinal epithelium, tumor-infiltrating Treg cells"
- my_evidence_quote: "Moving beyond profiling in situ proteome for intestinal epithelium, mammary glands, and Treg cells within tumors"
- source_step: 1
- why_the_engine_is_wrong: "The paper describes several materials that were used. An extracellular vesicles label alone leaves out other material studied."
- suggested_rule_fix (optional): "Return mixed when multiple distinct materials are explicitly identified."

### BUG-csipe4-07
- accession: PXD053158
- field: subtype
- engine_said: "unknown"
- my_label: "mixed: Luminal-A and TNBC"
- my_evidence_quote: "from luminal-A breast cancer (LABC) and triple-negative breast cancer (TNBC) patients"
- source_step: 5
- why_the_engine_is_wrong: "The experiment lists Luminal-A and TNBC as two subtypes studied and the engine misses both."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-08
- accession: PXD053787
- field: er_status
- engine_said: "unknown"
- my_label: "abstained"
- my_evidence_quote: "MDA-MB-231: ER-/PR-/Her2-"
- source_step: 5
- why_the_engine_is_wrong: "Table 1 explicitly gives ER status or MDA-MB-231, this is only one of the cell lines analyzed though so not enough for a full ER- classification."
- suggested_rule_fix (optional): "Return abstained when an explicit receptor status is given for only part of the sample set."

### BUG-csipe4-09
- accession: PXD053787
- field: her2_status
- engine_said: "unknown"
- my_label: "mixed: positive and negative"
- my_evidence_quote: "MDA-MB-231: ER-/PR-/Her2-"; "SK-BR-3: Her2 + breast cancer cell line"
- source_step: 5
- why_the_engine_is_wrong: "Table 1 identifies one cell line as positive and another as negative. Both were analyzed by mass spectrometry."
- suggested_rule_fix (optional): "Return mixed when explicit HER2 positive and negative statuses are tied to different samples within the accession."

### BUG-csipe4-10
- accession: PXD053787
- field: subtype
- engine_said: "unknown"
- my_label: "abstained"
- my_evidence_quote: "MDA-MB-231: ER-/PR-/Her2-"
- source_step: 5
- why_the_engine_is_wrong: "Table 1 gives ER-, PR-, and HER2- for MDA-MB-231 which is enough to derive TNBC. This evidence isn't enough to establish a subtype for the full accession though."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-11
- accession: PXD053787
- field: organism_context
- engine_said: "asserted: human (sample source not detailed)"
- my_label: "mixed: MDA-MB-231, MDA-MB-231-B2M2, SK-BR-3"
- my_evidence_quote: "MDA-MB-231-B2M2: derived from MDA-MB-231 with metastatic preference for brain; SK-BR-3:"
- source_step: 5
- why_the_engine_is_wrong: "Table 1 names the three breast cancer cell lines analyzed. The engine identifies the species but omits the specific cell lines."
- suggested_rule_fix (optional): "Report the specific cell line names when the source ties them to the proteomic samples."

### BUG-csipe4-12
- accession: PXD053787
- field: sample_type
- engine_said: "asserted: blood / immune cells"
- my_label: "asserted: cell lines"
- my_evidence_quote: "breast cancer cell lines derived from cancers with various affinities for brain"
- source_step: 1
- why_the_engine_is_wrong: "The engine's label of blood and immune cells omits the explicitly listed cell lines."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-13
- accession: PXD059147
- field: disease_context
- engine_said: "abstained"
- my_label: "asserted: breast cancer"
- my_evidence_quote: "We also characterized the molecular profile of PNI-competent breast cancer cells purified from the in vitro model."
- source_step: 1
- why_the_engine_is_wrong: "The description explicitly says the cells characterized were breast cancer cells."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-14
- accession: PXD059147
- field: organism_context
- engine_said: "asserted: human (samples source not detailed)"
- my_label: "asserted: MDA-MB-231"
- my_evidence_quote: "MDA-MB-231 cells from two-week old PNI model using a flow cytometer."
- source_step: 5
- why_the_engine_is_wrong: "The proteomics results identify MDA-MB-231 as the cell line. The engine identifies the species but not the specific cell line."
- suggested_rule_fix (optional): "Use the cell line name when the source explicitly connects it to the proteomics samples."

### BUG-csipe4-15
- accession: PXD059147
- field: sample_type
- engine_said: "unknown"
- my_label: "asserted: cell line"
- my_evidence_quote: "We used breast (MDA-MB-231) and prostate (LNCaP and LASCPC-01) cancer cell lines for these experiments."
- source_step: 5
- why_the_engine_is_wrong: "The paper identifies MDA-MB-231 as a breast cancer cell line."
- suggested_rule_fix (optional): "Use the sample type stated when the source explicitly connects it to the proteomics samples."

### BUG-csipe4-16
- accession: PXD060684
- field: er_status
- engine_said: "unknown"
- my_label: "abstained"
- my_evidence_quote: "Using a proteogenomic approach, we analyzed the antigenic repertoire of HR+ and triple-negative breast cancer (TNBC) models following Abemaciclib treatment."
- source_step: 1
- why_the_engine_is_wrong: "The description identifies the receptor-related groups that were analyzed. Neither HR+ nor TNBC establish ER status, but both are relevant to ER value."
- suggested_rule_fix (optional): "Return abstained when labels describe analyzed groups but not their ER status."

### BUG-csipe4-17
- accession: PXD060684
- field: her2_status
- engine_said: "unknown"
- my_label: "abstained"
- my_evidence_quote: "Using a proteogenomic approach, we analyzed the antigenic repertoire of HR+ and triple-negative breast cancer (TNBC) models following Abemaciclib treatment."
- source_step: 1
- why_the_engine_is_wrong: "The description identifies the receptor-related groups that were analyzed. Neither HR+ nor TNBC establish HER2 status, but both are relevant to HER2 value."
- suggested_rule_fix (optional): "Return abstained when labels describe analyzed groups but not their HER2 status."

### BUG-csipe4-18
- accession: PXD060684
- field: subtype
- engine_said: "unknown"
- my_label: "abstained"
- my_evidence_quote: "Using a proteogenomic approach, we analyzed the antigenic repertoire of HR+ and triple-negative breast cancer (TNBC) models following Abemaciclib treatment."
- source_step: 1
- why_the_engine_is_wrong: "The description names TNBC as one of the studied groups and the other group only as HR+. So subtype is covered for part of the accession."
- suggested_rule_fix (optional): "Return abstained when a subtype is stated for only part of the set."

### BUG-csipe4-19
- accession: PXD060684
- field: organism_context
- engine_said: "asserted: human (samples source not detailed)"
- my_label: "asserted: CAMA1, MDAMB231"
- my_evidence_quote: "To address these challenges, we investigated the impact of Abemaciclib on the immunopeptidome of two BC cell lines HR+ CAMA1 and TNBC MDAMB231 cells."
- source_step: 5
- why_the_engine_is_wrong: "The paper explicitly names CAMA1 and MDAMB231 as the lines used for immunopeptidomics. The engine leaves out both cell-line names."
- suggested_rule_fix (optional): "Report the cell-line names when the source explicitly identifies them as the models named in the experiment."

### BUG-csipe4-20
- accession: PXD060684
- field: sample_type
- engine_said: "unknown"
- my_label: "asserted: cell line"
- my_evidence_quote: "To address these challenges, we investigated the impact of Abemaciclib on the immunopeptidome of two BC cell lines HR+ CAMA1 and TNBC MDAMB231 cells."
- source_step: 5
- why_the_engine_is_wrong: "The paper explicitly names the samples used for immunopeptidomics as two breast cancer cell lines."
- suggested_rule_fix (optional): "Report cell line as sample_type when the source ties them directly to the samples in the expirement."

### BUG-csipe4-21
- accession: PXD062859
- field: disease_context
- engine_said: "abstained"
- my_label: "asserted: breast cancer"
- my_evidence_quote: "a dataset from an in-house experiment using T47D breast cancer cell line"
- source_step: 5
- why_the_engine_is_wrong: "The paper identifies the T47D breast cancer cells as the source of the FGFR2 set that was analyzed."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-22
- accession: PXD062859
- field: organism_context
- engine_said: "asserted: human cell line (in vitro)"
- my_label: "asserted: T47D"
- my_evidence_quote: "InstaNovo-P T47D cell phosphoproteomics"
- source_step: 1
- why_the_engine_is_wrong: "The dataset title identifies T47D as the cell line studied. The engine recognizes that the samples are a human cell line but doesn't state which specific one."
- suggested_rule_fix (optional): "Use the specific cell-line name when the dataset title identifies it as the model profiled."

### BUG-csipe4-23
- accession: PXD067936
- field: subtype
- engine_said: "asserted: Luminal A"
- my_label: "abstained"
- my_evidence_quote: "GYLATL1 promotes endocrine therapy resistance in luminal A-like breast cancer"
- source_step: 1
- why_the_engine_is_wrong: "The title says the subtype as Luminal A-like but it seems that the classification in the paper describes the patients from a different analysis. I was unable to find any explicit Luminal A classification for the samples."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-24
- accession: PXD067936
- field: organism_context
- engine_said: "asserted: human - patient-derived samples"
- my_label: "asserted: MCF7"
- my_evidence_quote: "MCF7 parental and LTED cells, and LTED GLYTL1 knockout clones KO1 and KO2"
- source_step: 1
- why_the_engine_is_wrong: "The data availability section ties this accession to th MCF7 cells and their derivatives. Since MDF7 is the root of the tested cells, it should be the organism_context."
- suggested_rule_fix (optional): n/a

### BUG-csipe4-25
- accession: PXD067936
- field: sample_type
- engine_said: "unknown"
- my_label: "asserted: cell line"
- my_evidence_quote: "We then performed quantitative proteomic analysis in the MCF7 parental, LTED and the two LTED GLYATL1 knockout clones"
- source_step: 5
- why_the_engine_is_wrong: "The proteomics results names the MCF7 groups that were analyzed and all the groups share the cell line sample type."
- suggested_rule_fix (optional): "Use cell line when the paper explicitly connects cultured cells to the deposited proteomics experiment."

### BUG-csipe4-26
- accession: PXD069792
- field: er_status
- engine_said: "unknown"
- my_label: "asserted: positive"
- my_evidence_quote: "tumor 1: 100%ER+/100% PR+, tumor 2: 100% ER+/80%PR+, and tumor 3: 95% ER+/95%PR+"
- source_step: 5
- why_the_engine_is_wrong: "ER positive is reported for all three tumors analyzed."
- suggested_rule_fix (optional): "When all analyzed tumors have matching ER statuses match, report the ER status as asserted."

### BUG-csipe4-27
- accession: PXD069792
- field: subtype
- engine_said: "unknown"
- my_label: "asserted: luminal"
- my_evidence_quote: "Tumor specimens were obtained from three patients diagnosed with early stage luminal breast cancer"
- source_step: 5
- why_the_engine_is_wrong: "The sample description explicitly states the three profiled tumors as luminal. It establishes luminal as the subtype but not if it is A or B."
- suggested_rule_fix (optional): n/a