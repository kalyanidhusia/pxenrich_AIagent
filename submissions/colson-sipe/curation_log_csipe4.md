### PXD046327
- deepest_step_reached: 5
- time_spent_min: 35
- fields_decided_at: {disease_context: 1, organism_context: 2, sample_type: 2, subtype: 1, er_status: 1, her2_status: 1}
- ambiguities: "The PRIDE description calls the analyzed cells TNBC. In the rules card it says to derive TNBC if the three receptor statuses are all negative, but was not sure if this was an assumption I should make both ways. Also er_status said abstained which I believe is because it says mitochondria-ER, which from my understanding does not refer to estrogen receptors like we were looking for."
- changed_my_mind: "Yes. I originally had er and her2_status as abstained but changed it to asserted negative based on TNBC after seeing the harness' results."
- ai_use: "Used Chat to help me with formatting and confirm certain rules. Not used for any benchmark decisions though."

### PXD037256
- deepest_step_reached: 5
- time_spent_min: 30
- fields_decided_at: {disease_context: 5, organism_context: 1, sample_type: 1, subtype: unknown, er_status: unknown, her2_status: unknown}
- ambiguities: "none"
- changed_my_mind: "Yes I changed my mind on disease context from asserted breast cancer to abstained."
- ai_use: "Used Chat to help me navigate through all the source steps."

### PXD047189
- deepest_step_reached: 5
- time_spent_min: 70
- fields_decided_at: {disease_context: unknown, organism_context: 5, sample_type: 5, subtype: unknown, er_status: unknown, her2_status: unknown}
- ambiguities: "The title and description discussed breast cancer but the mass spectrometry used HEK293T cells so it was not clear whether the samples were related to breast cancer or not."
- changed_my_mind: n/a
- ai_use: "Used Chat to understand the ambiguity and dialect used in the study."

### PXD053158
- deepest_step_reached: 5
- time_spent_min: 40
- fields_decided_at: {disease_context: 5, organism_context: 1, sample_type: 1, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "I am not sure if ER and HER2 status can be inferred from TNBC or if that is a one-way inference."
- changed_my_mind: "After reviewing the model's answer, I changed disease context from asserted breast cancer to abstained. The breast cancer evidence only covered part of the analyzed samples."
- ai_use: "Used chat to understand dialect."

### PXD053787
- deepest_step_reached: 5
- time_spent_min: 30
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 1, subtype: 5, er_status: 5, her2_status: 5}
- ambiguities: "ER status was only given for one of the cell lines instead of all three."
- changed_my_mind: n/a
- ai_use: "None"

### PXD059147
- deepest_step_reached: 5
- time_spent_min: 30
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 5, subtype: unknown, er_status: unknown, her2_status: unknown}
- ambiguities: "The paper names three cell lines but only MDA-MB-231 is mentioned in the proteomics section as the analyzed cell line."
- changed_my_mind: n/a
- ai_use: "Understand dialect such as PNI."

### PXD060684
- deepest_step_reached: 5
- time_spent_min: 45
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 5, subtype: 1, er_status: 1, her2_status: 1}
- ambiguities: "The step 5 page had more data than just for PXD060684 and I got confused on where the data was divided."
- changed_my_mind: n/a
- ai_use: "Used chat to help me understand the ambiguity."

### PXD062859
- deepest_step_reached: 5
- time_spent_min: 45
- fields_decided_at: {disease_context: 5, organism_context: 1, sample_type: 5, subtype: unknown, er_status: unknown, her2_status: unknown}
- ambiguities: "None"
- changed_my_mind: n/a
- ai_use: "Used chat to understand dialect"

### PXD067936
- deepest_step_reached: 5
- time_spent_min: 40
- fields_decided_at: {disease_context: 1, organism_context: 5, sample_type: 5, subtype: 1, er_status: 5, her2_status: 5}
- ambiguities: "The study discusses luminal-A patients but I couldn't find a subtype stated for the MCF7 samples. The paper also calls MCF7 an ER+ model, but I wasn't sure whether that counted for the knockout clones too."
- changed_my_mind: n/a
- ai_use: "Used chat to work through ambiguities."

### PXD069792
- deepest_step_reached: 5
- time_spent_min: 30
- fields_decided_at: {disease_context: 1, organism_context: 1, sample_type: 1, subtype: 1, er_status: 5, her2_status: 5}
- ambiguities: "None"
- changed_my_mind: n/a
- ai_use: "None"