# Three-book retrieval pilot

The manifest records exact ebook files, their acquisition URLs and SHA-256 hashes. Project Gutenberg identifies each of these ebooks as public domain in the USA. This pilot analyzes local copies from the [listed Project Gutenberg mirror](https://www.gutenberg.org/MIRRORS.ALL).

| Pilot ID | Work | Words counted | Passages |
| --- | --- | ---: | ---: |
| `pg-11` | [Alice’s Adventures in Wonderland](https://www.gutenberg.org/ebooks/11) | 26,630 | 167 |
| `pg-1342` | [Pride and Prejudice](https://www.gutenberg.org/ebooks/1342) | 127,494 | 797 |
| `pg-41445` | [Frankenstein, 1818 edition](https://www.gutenberg.org/ebooks/41445) | 72,665 | 454 |

The *Frankenstein* pilot uses ebook 41445, which explicitly identifies the 1818 edition. The public catalog currently links to ebook 84. *Walden* remains outside this pilot because its linked ebook also contains *On the Duty of Civil Disobedience*. Counts include material preserved inside the Gutenberg markers, such as front matter, contents, and notes.

## Diagnostic benchmark

The judgments identify passages containing the White Rabbit’s watch, Darcy’s first proposal, and the creature’s awakening. Each scene has a literal query and a paraphrase. The labels record selected positive anchors. A broader review would need to assess other passages, including overlapping windows.

At five results per query, mean precision was **0.133** and mean nDCG was **0.605**. Judgment coverage was **0.133** of the five slots per query. All three literal queries found their target at rank 1. The White Rabbit paraphrase found its target at rank 2. The Darcy and Frankenstein paraphrases missed their labeled passages in the first five.

The evaluator treats an unlabeled passage as grade zero and reports judgment coverage separately. Grades range from 0 (irrelevant) to 3 (directly relevant). Precision counts positive grades and divides by the requested cutoff, including when fewer results are returned. nDCG compares discounted gains with the ideal order of the available judgments. These scores describe six hand-picked queries and a sparse set of labels. They cannot establish general search quality.

Run the [documented pilot commands](../../README.md#reproduce-the-three-book-pilot) to reproduce the report. The evaluator includes hashes of the corpus and judgment files in its output.

## Semantic comparison

The same 1,418 passages were indexed locally using [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. The ONNX pipeline averages token vectors with the attention mask and L2-normalizes each passage and query before computing cosine similarity. Inputs are capped at 256 tokenizer tokens, so some matches may depend on a passage’s opening portion.

| Method | Mean precision@5 | Mean nDCG@5 | Judgment coverage@5 |
| --- | ---: | ---: | ---: |
| TF-IDF cosine | 0.133 | 0.605 | 0.133 |
| MiniLM cosine | 0.067 | 0.333 | 0.067 |

MiniLM ranked the White Rabbit target first for both Alice queries. It missed the labeled Darcy and Frankenstein passages at five for both phrasings. The shared evaluation treats unjudged results as zero, so the observed gap describes the six anchor queries only. The two reports and existing anchors produced 58 query–passage candidates for review, including 50 without grades. [Reproduce the comparison and build a review pool](../../README.md#compare-semantic-search-and-prepare-a-review).

## 160-word pilot experiment

We built a separate corpus and MiniLM index from the same three source files, with the same cleaned text and 40-word overlap. The pinned tokenizer counted tokens with padding and truncation disabled. Counts include special tokens and repeated text in overlapping windows.

| Edition | 200 words, above cap / total | 160 words, above cap / total |
| --- | ---: | ---: |
| Alice’s Adventures in Wonderland | 138 / 167 | 11 / 222 |
| Pride and Prejudice | 460 / 797 | 3 / 1,063 |
| Frankenstein (1818) | 139 / 454 | 0 / 606 |
| **Total** | **737 / 1,418 (51.97%)** | **14 / 1,891 (0.74%)** |

We ran the six original queries with TF-IDF and the pinned MiniLM model against both corpora. For each query, we recorded the first result in the top five containing the entire reference span. All reference spans are in existing positively judged passages. The comparison uses cleaned-text offsets shared by both corpora. A dash means the full span was absent in the top five.

| Query and reference span | TF-IDF 200 → 160 | MiniLM 200 → 160 |
| --- | ---: | ---: |
| Alice literal, watch | 1 → 1 | 1 → 1 |
| Alice paraphrase, watch | 2 → 3 | 1 → — |
| Darcy literal, declaration | 1 → 1 | — → — |
| Darcy paraphrase, declaration | — → — | — → — |
| Darcy paraphrase, refusal | — → — | — → — |
| Frankenstein literal, November | 1 → 1 | — → 4 |
| Frankenstein paraphrase, awakening | — → — | — → — |

The end-exclusive offsets are `pg-11:1559–1599` (watch), `pg-1342:368870–368900` (declaration), `pg-1342:370743–370781` (refusal), `pg-41445:76314–76338` (November), and `pg-41445:76734–76778` (awakening). They measure recovery of selected text spans. Human judgments on the shorter passages are still needed for comparable precision or nDCG. The 200-word benchmark reproduced its saved scores. The shorter windows reduce truncation sharply, while the MiniLM results trade the Alice paraphrase for the Frankenstein literal marker. The 200-word corpus remains the atlas input. [Rebuild the shorter corpus and index](../../README.md#reproduce-the-three-book-pilot).

For reader review, the 200-word queue has 57 ungraded query–passage pairs and the 160-word queue has 59. Each combines the top five from TF-IDF and MiniLM with one window that fully contains each reference span. Where several windows qualify, we chose the closest midpoint to the span, then the earlier window. Duplicate passage IDs are pooled once per query, and both queues begin with blank grades. Rebuilding both pools from the [shared queries and reference offsets](paired_review_queries.json) matched the saved queues byte for byte. [Build and open the queues](../../README.md#grade-passage-candidates-in-the-browser).

## Expanded atlas cohort

The [atlas manifest](atlas_manifest.json) keeps the original three editions and adds 17 exact ebook records. Each addition links to the Project Gutenberg catalog record checked for its U.S. public-domain designation and records the mirror URL and checksum of the downloaded bytes. The cohort includes novels, shorter fiction, poetry, plays, essays, and autobiographical writing. It remains a convenience sample for local analysis.

Processing produced 20 edition vectors from 5,990 passages. The refined projection retained **35 of 60 top-three neighbor slots (58.3%)**, up from **28 of 60 (46.7%)** with classical multidimensional scaling on the same vectors. Across 20 builds each omitting one edition, the refinement scored higher in 19 and tied in one, retaining 680 of 1,140 slots versus 536 for classical scaling. These overlapping subsets measure sensitivity to removing one edition. They give no estimate for a new corpus. Two builds from identical inputs produced byte-identical JSON. The profile displays the edition's full-vector neighbors.

The original six diagnostic queries were evaluated again against the 20 editions. Mean nDCG@5 was **0.605 for TF-IDF** and **0.333 for MiniLM** on the existing sparse labels. That pool has 59 candidate pairs across six queries, with 8 carried-over grades and **51 ungraded pairs**. A separate [draft query set](atlas_queries.json) targets six of the added editions. The top five from each method produced 49 distinct query–passage pairs in that pool. All 49 await grades. [Run the expanded pilot](../../README.md#run-the-local-20-edition-atlas).

## Projection comparison on 40 editions

The [40-edition manifest](atlas_scale_manifest.json) preserves the first 20 sources byte for byte and adds 20 distinct English-language ebook editions. The additions were checked against Gutenberg's catalog metadata for the exact ebook ID, title, language, and stated U.S. public-domain status. Raw and cleaned text hashes were unique across the cohort. The files remain local. One candidate ebook lacked a usable plain-text download and the catalog marked a candidate translation copyrighted, so both were replaced before indexing.

Each method uses the same sorted, normalized MiniLM edition vectors for its cohort. A retained slot is a full-vector cosine neighbor that also appears among the same number of nearest map points by Euclidean distance. UMAP 0.5.12 used cosine distance, 15 neighbors, minimum distance 0.1, two output dimensions, and seeds 0 through 4 with one thread. The comparison environment used NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, Numba 0.68.1, and PyNNDescent 0.8.0. These seeds measure variation within this configuration. [UMAP reproducibility](https://umap-learn.readthedocs.io/en/latest/reproducibility.html).

The 40 editions produced 21,860 passages. Of these, 13,190 (60.3%) exceeded the model's 256-token cap including special tokens, so those embeddings represent only the opening of each passage. Front matter inside the Gutenberg markers also contributes to the vectors. The comparison measures how well the map preserves this embedding model's neighborhoods.

| Cohort | Classical MDS, top 3 | Refined MDS, top 3 | UMAP, top 3 across five seeds |
| --- | ---: | ---: | ---: |
| 20 editions | 28/60 (46.7%) | 35/60 (58.3%) | 30–37/60 (50.0–61.7%) |
| 40 editions | 42/120 (35.0%) | 41/120 (34.2%) | 48–51/120 (40.0–42.5%) |

At 40 editions the refinement kept one fewer top-three slot than classical scaling, so the atlas builder selected classical scaling. At five neighbors the order reversed, with 92 of 200 slots for the refinement and 88 for classical scaling. UMAP led on the primary top-three metric across all five seeds for the larger cohort. The optional side-by-side preview shows the selected classical MDS map alongside UMAP seed 0, which kept 48 of 120 slots.

The original 20 work vectors matched exactly after expansion. Restricting both map layouts to those editions, each MDS method kept 42 of 60 top-three map neighbor slots across the two cohort sizes when compared with itself. UMAP kept 28–37 of 60 across the five seed-matched comparisons. The two actual exports kept 32 of 60 slots because the builder also switched from refined to classical MDS. These checks measure stability of local neighbors across this expansion. [Reproduce the comparison](../../README.md#compare-projections-on-the-40-edition-cohort).

The local 40-edition atlas opens in classical MDS. We prioritized keeping familiar map neighborhoods across corpus updates. The displayed UMAP seed preserves six more full-vector neighbor slots on the 40-edition map, while classical MDS preserves five more map neighbor slots across the expansion. UMAP and the side-by-side view remain available for reader review.

### Passage coverage and opening material

The 40-edition audit verified 3,495,769 words and all 21,860 passage IDs and offsets, with no exact cleaned-text duplicates. Edition coverage ranged from seven passages for *The Raven* to 1,355 for *The Republic*. After adding the Gutenberg edition-selection signal, 29 editions had a flagged first passage. Categories overlap. [Run the coverage audit](../../README.md#check-corpus-coverage)

| Signal | Editions | Findings from the openings |
| --- | ---: | --- |
| Contents heading | 26 | Includes chapter, scene, and cast lists. The first passages of *Alice's Adventures in Wonderland*, *Heart of Darkness*, and *Emma* also contain story text. The first passage of *Crime and Punishment* contains the translator's preface. |
| Transcriber note | 3 | Found in the 1818 *Frankenstein* (`pg-41445`), *Pygmalion* (`pg-3825`), and *Beyond Good and Evil* (`pg-4363`). Their first passages also reach preface text. |
| Digitization credit | 1 | Found in the opening of the Benjamin Franklin autobiography (`pg-20203`), alongside image captions and a contents list. |
| Gutenberg edition selection | 1 | Found at the start of *On the Origin of Species* (`pg-1228`), followed by title-page material and an epigraph. |

Keep the current text boundaries. The first-window signals identify mixed material, so a future experiment should isolate exact digitization or navigation spans and rebuild separately before comparing retrieval and atlas results.

Using the pinned MiniLM tokenizer with padding and truncation disabled, we counted windows exceeding 256 tokens, including special tokens. All alternatives used the same cleaned texts, word pattern, and 40-word overlap.

| Maximum words per passage | Total passages | Above the token cap |
| --- | ---: | ---: |
| 200, current | 21,860 | 13,190 (60.34%) |
| 160 | 29,136 | 688 (2.36%) |
| 150 | 31,784 | 249 (0.78%) |

This 40-edition experiment measured token coverage. The [three-book experiment](#160-word-pilot-experiment) separately measured ranked search results at 160 and 200 words. The current atlas, index, and benchmark still use the 200-word windows.
