# Curation log — mkelley2

### PXD046327
- deepest_step_reached: 2
- time_spent_min: 60
- fields_decided_at: {disease_context: 1, organism_context: 1, sample_type: 2, subtype: 1, er_status: 1, her2_status: 1}
- ambiguities: "ER in mitochondria-ER contacts refers to endoplasmic reticulum. The receptor labels use the dataset's TNBC description. The rules card does not explicitly list that direction of inference."
- changed_my_mind: "I initially called the sample purified mitochondria-ER junctions. After the first benchmark run, I read the full PRIDE protocol and found that it describes both total cell lysates and mitochondria-ER contacts. I updated the label to mixed because the protocol describes both materials."
- ai_use: "I read the source pages, located and supplied specific quotes, wrote rationale sentences, and made the final label decisions. AI explained terms, looked up additional sources, suggested some labels and rationale wording, edited the JSON, ran the benchmark, and helped document disagreements."

### PXD037256
- deepest_step_reached: 5
- time_spent_min: 60
- fields_decided_at: {disease_context: 2, organism_context: 1, sample_type: 1, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "The study includes two disease contexts and both 2D and 3D cultures. The paper's HER2 passage describes prior research and does not report receptor status for these samples. I did not find an explicit subtype or ER status in the sources I checked. I read the linked paper before the later file-list review."
- changed_my_mind: "I kept the labels after reviewing the disagreements. After verifying the ProteomeCentral evidence for organism context and sample type, I updated their citations to step 1."
- ai_use: "I read the source pages, located and supplied specific quotes, wrote rationale sentences, and made the final label decisions. AI explained terms, searched source text and files, suggested some labels and rationale wording, edited the JSON, ran the benchmark, and helped document disagreements."

### PXD040482
- deepest_step_reached: 5
- time_spent_min: 75
- fields_decided_at: {disease_context: 1, organism_context: 1, sample_type: 2, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "The paper describes ER expression for MCF7 in general. Its HER2 passage concerns MDA-MB-231, which I did not find among the samples in this accession."
- changed_my_mind: "I replaced the generic cell-line description after finding the MCF7 name. I initially considered ER-positive, then chose abstained after checking the scope of the paper's ER statement. I initially considered abstained for HER2, then chose unknown after checking which cell line the HER2 passage describes."
- ai_use: "I chose the labels, found the quotes, and wrote the rationales. AI linked the source pages, explained terminology and status definitions, made a readable copy of the SDRF, checked that file for explicit subtype terms, and formatted and checked my JSON entries."

### PXD055422
- deepest_step_reached: 5
- time_spent_min: 30
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 1, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "The dataset description says the fibroblasts were isolated from breast cancer tissue. I did not establish organism context, subtype, ER status, or HER2 status from the sources I could read. At step 5 I could access the abstract and data availability statement, and the full Methods were unavailable."
- changed_my_mind: "No changes to recorded labels."
- ai_use: "I read the sources, chose the labels, selected the evidence quote, and wrote the rationales. AI provided source links, explained terminology and field definitions, checked which sections my pasted paper text contained, and formatted and checked my JSON."

### PXD059920
- deepest_step_reached: 5
- time_spent_min: 25
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 1, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "The repository gives the human species. I used the paper to establish the source of the tissue samples. I used the sample-selection statement for ER and HER2 status and the PAM50 cluster description for subtype."
- changed_my_mind: "I first looked at species and cell type for organism context, then used the paper's statement about the enrolled patients."
- ai_use: "I read the sources, chose the labels and quotes, and wrote the rationales. AI provided source links, pointed me to the ethics section in my pasted paper and the sample-selection section, explained the field definitions, and formatted and checked my JSON."

### PXD060651
- deepest_step_reached: 5
- time_spent_min: 45
- fields_decided_at: {disease_context: 1, organism_context: 2, sample_type: 1, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "I distinguished the ChIP-MS experiment from the separate nucleolar analysis in the paper. The mouse mammary gland discussion did not establish a breast cancer subtype for these cell lines. The SNU13 discussion mentions HER2-positive breast cancer without stating HER2 status for the cells in this experiment."
- changed_my_mind: "I initially recorded organism context as asserted and then changed it to mixed after reviewing how the decision ladder applies to the four named cell lines in the PRIDE protocol."
- ai_use: "I chose the labels, selected the quotes, and wrote the rationales. AI supplied source links, explained terminology and how the status rules apply to multiple named cell lines, pointed me to the figure and Supplemental Methods, checked the main article text I pasted for explicit subtype terminology, and formatted and checked the JSON."

### PXD061628
- deepest_step_reached: 5
- time_spent_min: 30
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 5, subtype: 1, er_status: 5, her2_status: 5}
- ambiguities: "The paper describes several experiments. I used the quantitative proteomics Methods section for the cell line and collected material. I found general receptor information in the introduction and did not find a receptor statement for the proteomics experiment."
- changed_my_mind: "I first considered cell lines as the sample type, then specified protein precipitates after reading what the Methods say was collected."
- ai_use: "I selected the labels and quotes and supplied the rationales. AI helped locate the iProX record and the proteomics Methods subsection, explained the distinction between the cell line and the collected material, and formatted and checked my JSON."

### PXD062004
- deepest_step_reached: 2
- time_spent_min: 15
- fields_decided_at: {disease_context: 1, organism_context: 2, sample_type: 1, subtype: 2, er_status: 2, her2_status: 2}
- ambiguities: "The description names DCIS and invasive breast cancer regions and describes the tissue used. I did not find the tissue's collection source, a molecular subtype, or receptor statuses in the first two steps. ProteomeCentral lists the publication as pending."
- changed_my_mind: "No changes to recorded labels."
- ai_use: "I chose the labels, found the quote, and supplied the rationales. AI provided repository links, explained field definitions, checked for a linked paper, and formatted and checked my JSON."

### PXD062164
- deepest_step_reached: 2
- time_spent_min: 20
- fields_decided_at: {disease_context: 2, organism_context: 1, sample_type: 1, subtype: 1, er_status: 1, her2_status: 1}
- ambiguities: "The study investigates breast cancer progression. The mass spectrometry samples in this accession were exosomes from AC16 heart cells. I used the PRIDE Diseases entry for disease context and the ProteomeCentral description for the exosomes and their origin."
- changed_my_mind: "I first considered breast cancer from the title, then chose cardiovascular system disease after checking the PRIDE properties and the source of the exosomes. I considered unknown for subtype and chose not_evaluable after checking whether the field applies to the material analyzed."
- ai_use: "I chose the labels, selected the quotes, and supplied the rationales. AI found source links, explained the distinction between the study's focus and the samples in the accession, reviewed how the status definitions apply, and formatted and checked my JSON."

### PXD073763
- deepest_step_reached: 5
- time_spent_min: 20
- fields_decided_at: {disease_context: 2, organism_context: 1, sample_type: 2, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "The record lists two diseases and names two cell lines. The processing protocol describes both the flash-frozen pellets and the peptide fractions prepared from them. I used the pellet description for sample type. I did not find a specific subtype or ER or HER2 status for the breast cancer samples in the sources I checked."
- changed_my_mind: "No changes to recorded labels."
- ai_use: "I chose the labels, selected the source passages, and supplied the rationales. AI linked the sources, explained the sample preparation terms, pointed me to the cell-culture section of the paper, and formatted and checked my JSON."

The first benchmark run was on November 16, before any label commit. The November 13 instructions directed local validation before submission. The November 19 protocol requires a commit before the first run.

AI helped organize my notes for the reflection.
