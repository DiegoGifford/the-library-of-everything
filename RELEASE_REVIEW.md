# v1 release bundle review

Reviewed December 18, 2026. The ten-file v1 candidate is `data/processed/releases/loe-v1-site.zip`. Its SHA-256 is `fb28e8027206a941b2c8163798f7e9ef4493dd7c3bfd64669dd3ad60df51ae89`. The earlier nine-file candidate reviewed for provenance had SHA-256 `b96228b9deb201a623cd9f653205812a96c6a82b52cd533385f6ad09fe65188b`. Both candidates contain the same sample CSV, artwork and atlas JSON bytes.

| Material | v1 candidate | Scope for future releases |
| --- | --- | --- |
| Five-book catalog | Bundled with canonical ebook links, work-level dates, and unverified text-rights notices. | Review the relevant files, editions, and jurisdictions before adding any text. |
| Two WebP illustrations | Bundled with an OpenAI ImageGen credit in the catalog footer. | Any artwork reuse terms are a separate decision. |
| Forty-edition atlas | Bundled with both map layouts, metadata, and source links. The rights notes describe the source records and local analysis. | Any reuse terms for the derived JSON are a separate decision. |
| Project code | The project uses the [MIT License](LICENSE) for its code. The ZIP includes the license and the site footer links to it. | Artwork, data, and third-party materials have separate terms or rights considerations. |

## Sample catalog

The archived CSV is byte-identical to `data/sample/books.csv`. All five rows contain bibliographic fields, curated subjects, source links, and rights notes. The audit found zero validation errors, five unresolved rights notes, and evidence URLs for all five dates. Project Gutenberg permits links to its canonical ebook landing pages. Gutendex identifies its service as an API for Project Gutenberg metadata. Keep the attribution and existing unverified rights status. [Project Gutenberg linking policy](https://www.gutenberg.org/policy/linking.html) · [Gutendex documentation](https://gutendex.com/)

| Catalog ID | Date evidence and edition notes |
| --- | --- |
| `pg-1342` | Jane Austen's House dates the first edition of *Pride and Prejudice* to January 1813. The ebook link identifies the Gutenberg record. [First edition record](https://janeaustens.house/object/pride-and-prejudice-first-edition/) |
| `pg-11` | The Morgan Library & Museum identifies the withdrawn 1865 first issue of *Alice's Adventures in Wonderland*. Keep the existing note about that issue. [Morgan catalog record](https://www.themorgan.org/printed-books/246978) |
| `pg-84` | The Library of Congress dates its first edition of *Frankenstein* to 1818. Gutenberg's record 84 points readers to separate records 41445 for the 1818 edition and 42324 for the 1831 edition. The atlas uses 41445. [Library of Congress first edition](https://www.loc.gov/resource/rbc.2018gen51218v1/?st=gallery) · [Gutenberg record 84](https://www.gutenberg.org/ebooks/84) |
| `pg-2701` | The Library of Congress documents the 1851 original of *Moby-Dick*. The same Gutenberg ID appears in the atlas, which uses the source's fuller title. [Library of Congress publication evidence](https://blogs.loc.gov/loc/2013/02/a-whale-of-an-acquisition/) · [Gutenberg record 2701](https://www.gutenberg.org/ebooks/2701) |
| `pg-205` | The Library of Congress dates *Walden* to 1854. Gutenberg record 205 also contains *On the Duty of Civil Disobedience*, as the sample note says. The ebook is outside the current atlas cohort. [Library of Congress exhibition](https://www.loc.gov/exhibits/america-reads/1750-to-1899.html) · [Gutenberg record 205](https://www.gutenberg.org/ebooks/205) |

The exact Library of Congress links in the CSV for *Frankenstein* and *Walden* could not be read through the research tool. The alternate Library of Congress pages above support both dates. Checked all five date claims and all five Gutenberg source IDs. The catalog's date citations serve as evidence links and the ZIP carries no scans from those institutions.

## Artwork

Both ZIP images matched the repository files byte for byte and decoded as WebP. Visual inspection showed a decorative reading-room scene and five decorative bookplates. The catalog footer reads “Reading-room and bookplate illustrations generated with OpenAI ImageGen.” [Artwork provenance and prompts](web/assets/ARTWORK.md)

| Asset | SHA-256 |
| --- | --- |
| `web/assets/reading-room.webp` | `f4b5687f5644358e8e7878f18dd4d1b3dca51e0d4f1373eaa9c469df6886850b` |
| `web/assets/bookplates.webp` | `6c181e6945849ed1cd2b9941450d166b0f933fe536e85c0123bb426685b334ff` |

OpenAI's individual terms address rights between the user and OpenAI, subject to applicable law. The U.S. Copyright Office considers human authorship when assessing copyrightability of AI-assisted work. This release credits the artwork's source. Any grant of reuse rights would be a separate decision. [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/) · [U.S. Copyright Office report on AI output](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf)

## Forty-edition atlas

- The browser file `data/atlas.json` has SHA-256 `29c4f1c6116c2cc1506b90494f5e18b4674bfaf9bde7c4f66e54f80cefed4ffb`. It contains canonical source links, edition titles and IDs, per-edition passage counts, rights evidence notes, MDS and UMAP coordinates, retention counts, similarity scores, and model and input provenance. The ZIP excludes ebook files, excerpts, raw source records, private reader feedback, model weights, and vector files.
- The 40 IDs, titles, source URLs, and rights notes matched the [cohort manifest](data/pilot/atlas_scale_manifest.json). All 40 local ebook hashes matched the manifest. The corpus and work-vector hashes embedded in the browser file also matched the local inputs. The 40 edition counts sum to 21,860 passages, and both layouts cover all 40 IDs. The two layouts retain 42 and 48 of 120 full-vector neighbor slots, respectively.
- Checked the reported U.S. public-domain status for all 40 exact ebook IDs. Twenty saved Project Gutenberg RDF records each declare CC0 for the catalog metadata and separately report the named ebook's U.S. status. The other 20 were checked against their current ebook landing pages. For any later ebook or passage release, verify the exact edition, including translations and bundled works, and the intended jurisdictions and use. [Project Gutenberg offline catalogs](https://www.gutenberg.org/ebooks/offline_catalogs.html) · [Project Gutenberg permissions](https://www.gutenberg.org/policy/permission.html)
- The pinned MiniLM revision lists Apache-2.0. The atlas page describes the derived metadata scope and its profiles link to the source records. [Pinned MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)

## GitHub Pages handoff

The manual workflow builds from `data/release/atlas.json`, the metadata file extracted from the reviewed ZIP. It verifies `data/release/atlas.sha256`, builds the allowlisted ZIP, and extracts that ZIP for the Pages artifact. The local run produced the same ten files and a byte-identical ZIP. The workflow is local and has yet to run on GitHub.

After publication is authorized:

1. In **Settings → Pages → Build and deployment**, select **GitHub Actions** as the source before pushing the release if Pages currently publishes from a branch. [GitHub Pages publishing sources](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
2. Get the reviewed files onto the default branch and wait for **Checks** to pass. In **Actions → Publish Library of Everything**, select **Run workflow** and use the reviewed branch. The Pages workflow uses a manual trigger. [Manual workflow runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
3. After the Pages job succeeds, check the reported site URL. Verify catalog search, the ImageGen credit and license link, and that **Atlas** loads all 40 editions and switches between MDS and UMAP. Compare `data/atlas.json` against the digest in `data/release/atlas.sha256`.
