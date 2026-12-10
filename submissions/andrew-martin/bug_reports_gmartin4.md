# Engine-disagreement reports (Form 2): Andrew Martin (gmartin4)

One entry per confirmed disagreement where I believe my label is right and the engine is wrong. The factual fields below (engine output, my label, quote, step) are copied from my benchmark records and the engine's stored assertions. The `why_the_engine_is_wrong` and `suggested_rule_fix` lines are mine to write.



### BUG-gmartin4-01
- accession: PXD046327
- field: er_status
- engine_said: "abstained (scope: study_focus): The study involves ER as a subject of investigation, but the metadata does not state the cohort's receptor status."
- my_label: "asserted: negative"
- my_evidence_quote: "we aimed to determine the metabolic role of CDK4 in TNBC cells."
- source_step: 2
- why_the_engine_is_wrong: "It thinks that ER is Estrogen receptor, but in this context it is endoplasmic reticulum"
- suggested_rule_fix (optional):

### BUG-gmartin4-02
- accession: PXD042941
- field: subtype
- engine_said: "asserted: triple-negative (TNBC)" (source_type: keywords)
- my_label: "mixed"
- my_evidence_quote: "Associated raw file QEp22-2406_Park_scramb1-MDA-MB231.raw... Associated raw file QEp22-2384_Park_scramb1-U87.raw"
- source_step: 1
- why_the_engine_is_wrong: "no mention of TNBC except in the keywords, a breast cancer cell line is mentioned in this raw file (MDA-MB-231), but nothing else of TNBC is mentioned"
- suggested_rule_fix (optional): 

### BUG-gmartin4-03
- accession: PXD042941
- field: er_status
- engine_said: "asserted: negative" (note: "Derived: triple-negative = ER-, PR-, HER2- by definition."; source_type: description)
- my_label: "abstained"
- my_evidence_quote: "Associated raw file QEp22-2406_Park_scramb1-MDA-MB231.raw"
- source_step: 1
- why_the_engine_is_wrong: "no mention of TNBC except in the keywords, so the engine should not be able to derive anything, but it did"
- suggested_rule_fix (optional): 

### BUG-gmartin4-04
- accession: PXD042941
- field: her2_status
- engine_said: "asserted: negative" (note: "Derived: triple-negative = ER-, PR-, HER2- by definition."; source_type: description)
- my_label: "abstained"
- my_evidence_quote: "Associated raw file QEp22-2406_Park_scramb1-MDA-MB231.raw"
- source_step: 1
- why_the_engine_is_wrong: "no mention of TNBC except in the keywords, so the engine should not be able to derive anything, but it did"
- suggested_rule_fix (optional): 

### BUG-gmartin4-05
- accession: PXD042941
- field: organism_context
- engine_said: "asserted: human – patient-derived samples" (source_type: species_field; evidence text is the keyword list)
- my_label: "mixed: human and animal"
- my_evidence_quote: "Finally, we demonstrate efficacy of TRA2β-PE-targeting ASOs in preclinical 3D organoid and in vivo patient-derived xenograft models."
- source_step: 1
- why_the_engine_is_wrong: "xenograft means you are putting another species sample into another species. so they put human tissue in another creature, a mouse"
- suggested_rule_fix (optional): 

### BUG-gmartin4-06
- accession: PXD042941
- field: sample_type
- engine_said: "asserted: patient-derived xenograft (PDX); organoid / tumoroid" (source_type: keywords)
- my_label: "mixed"
- my_evidence_quote: "Finally, we demonstrate efficacy of TRA2β-PE-targeting ASOs in preclinical 3D organoid and in vivo patient-derived xenograft models. Associated raw file QEp22-2406_Park_scramb1-MDA-MB231.raw... Associated raw file QEp22-2384_Park_scramb1-U87.raw"
- source_step: 1
- why_the_engine_is_wrong: "should be mixed due to the fact that there are two raw files that mention breast and brain cancer cell lines"
- suggested_rule_fix (optional): 

### BUG-gmartin4-07
- accession: PXD045048
- field: sample_type
- engine_said: "unknown" (note: "No sample-type terms found in available metadata.")
- my_label: "asserted: cell line"
- my_evidence_quote: "Whole-cell extracts of 4T1-AKR1B1 and 4T1-GFP cells were prepared in biological triplicates."
- source_step: 2
- why_the_engine_is_wrong: The engine never looked into the PRIDE data set so it did not see the information I was using for the JSON accession.
- suggested_rule_fix (optional): 
