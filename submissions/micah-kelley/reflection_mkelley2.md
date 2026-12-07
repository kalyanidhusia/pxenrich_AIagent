# Benchmark curation reflection

`organism_context` was the hardest field for me. It took me longer than the other fields to figure out exactly where the samples came from and what I was looking for. Most of the other fields felt more consistent across the datasets. For organism context, the wording and the place I had to look changed from one record to the next. A species entry could tell me the material was human, and I still had to figure out whether it came from an established cell line or directly from a patient.

One improvement would be to make the extractor look for “cell line” or “cell lines” in the sample description and processing protocol, then capture any names that the text explicitly identifies as being used in the experiment. A mention without a name or a clear connection to the samples should leave the field unresolved. Knowing which keyword to search for helped me find the right evidence, and this rule would make that same first step more consistent.
