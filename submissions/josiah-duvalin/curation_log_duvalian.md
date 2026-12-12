### PXD046327
- deepest_step_reached: 5
- time_spent_min: ~70
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 2, subtype: 1, er_status: 1, her2_status: 1}
- ambiguities: "Steps 1-4 suggested just human organisms, but Step 5 mentioned xenographs multiple times. Not sure if the lack of ER or HER2 mentioned anywhere makes it non-evaluable, and if the step for that decision would be Step 5."
- changed_my_mind: "Misunderstood domain of sample_type and initially labeled it as 'Homo sapien.' Relabeled as 'cell line.' Originally labeled er_status and her2_status as non_evaluable since they weren't explicitlty mentioned, but realized that they can be safely inferred 'asserted: negative' by TNBC, which is a crucial part of the study. This second change of mind came when I was filling out records for PXD053436, which was also a TNBC subtype. I realized that TNBC inherently meant a negative ER and HER2 status, and changed my mind based on that realization in this accession. Since I had not run the benchmark harness until after I had completed all the records and accessions, the change of mind could not have originated from the harness results."
- ai_use: "Asked Claude to clarify what 'ER' in 'mitochondria-ER' meant; discovered it wasn't estrogen receptors but rather endoplasmic reticulum. No labels or rationales AI-generated."

### PXD037256
- deepest_step_reached: 2
- time_spent_min: 86
- fields_decided_at: {disease_context: 1, organism_context: 1, sample_type: 1, subtype: 2, er_status: 1, her2_status: 1}
- ambiguities: "No real ambiguities; I just need more practice and a clear definition of the domains of each field's `expected_value`"
- changed_my_mind: "Conflated organism_context with sample_type and labled it 'mixed:cell line and organoid'; relabeled them 'asserted:H460 and MCF7.'"
- ai_use: "Asked Claude what H460 and MCF7 are. No labels or rationales AI-generated."

### PXD023666
- deepest_step_reached: 5
- time_spent_min: 50
- fields_decided_at: {disease_context: 2, organism_context: 5, sample_type: 2, subtype: 2, er_status: 2, her2_status: 2}
- ambiguities: "None"
- changed_my_mind: ""
- ai_use: "Asked Claude what HORMAD1 is. Asked Gemini how the samples were mainly processed. No lables or rationales AI-generated."

### PXD042971
- deepest_step_reached: 5
- time_spent_min: 44
- fields_decided_at: {disease_context: 1, organism_context: 2, sample_type: 5, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "None"
- changed_my_mind: "At first I labeled the sample type as mAb since that was the subject of study, but then I realized that we're looking for the sample type that the mAbs are being tested on, so I changed the label to cell culture."
- ai_use: "None"

### PXD046353
- deepest_step_reached: 5
- time_spent_min: 29
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 2, subtype: 1, er_status: 1, her2_status: 1}
- ambiguities: "This accession is rather similar to the first calibration accession, but the method of study was slightly different. It seemed that these two accessions are part of a series of at least 3 studies. However, this didn't make any of the records explicitly ambiguious; I just observed and deemed interesting to note."
- changed_my_mind: "N/A"
- ai_use: "None"

### PXD046652
- deepest_step_reached: 4
- time_spent_min: 56
- fields_decided_at: {disease_context: 1, organism_context: 4, sample_type: 2, subtype: 2, er_status: 1, her2_status: unknown}
- ambiguities: "None"
- changed_my_mind: ""
- ai_use: "None"

### PXD053436
- deepest_step_reached: 5
- time_spent_min: 40
- fields_decided_at: {disease_context: 1, organism_context: 2, sample_type: 5, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "none"
- changed_my_mind: "no"
- ai_use: "Asked Gemini what the Mus musculus organism is, as seen in the SDRF; learned that it was a mouse, which I suspected from the description of the study. No labels or rationales AI-generated."

### PXD056499
- deepest_step_reached: 5
- time_spent_min: 45
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 5, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "None"
- changed_my_mind: "no"
- ai_use: "None"

### PXD066045
- deepest_step_reached: 5
- time_spent_min: 76
- fields_decided_at: {disease_context: 2, organism_context: 5, sample_type: 5, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "None"
- changed_my_mind: "no"
- ai_use: "None"

### PXD067744
- deepest_step_reached: 5
- time_spent_min: 76
- fields_decided_at: {disease_context: 1, organism_context: 2, sample_type: 2, subtype: unknown, er_status: unknown, her2_status: unknown}
- ambiguities: "None"
- changed_my_mind: "no"
- ai_use: "None"
