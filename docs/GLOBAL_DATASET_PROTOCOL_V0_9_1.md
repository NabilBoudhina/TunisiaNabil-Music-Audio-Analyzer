# TNMAA Global Music Dataset Protocol — V0.9.1

## 1. Two independent annotation dimensions

**Cultural/style metadata** describes the recording context: country, region, musical tradition, genre and subgenre. **Acoustic-source annotation** describes the audible source: instrument family and instrument label. A genre such as Jazz, Trap or Mezwed must never be stored as an instrument family.

## 2. Suggested coverage

- Tunisia and Maghreb: Malouf, Mezwed, Tunisian Shaabi, Tunisian Rap, Raï, Algerian and Moroccan Chaabi.
- Arabic repertoires: Arabic Pop, Khaliji and Levantine Pop.
- African repertoires: Afrobeat, Afropop, Amapiano, Highlife and Mbalax.
- Global popular styles: Pop, Rock, Hip-Hop, Rap, R&B, Reggae, Salsa, Samba and Flamenco.
- Jazz and blues.
- Art music: Classical, Baroque, Romantic and Contemporary Classical.
- Electronic styles: EDM, House, Techno, Trap and Drum & Bass.

The starter instrument vocabulary includes Oud, Ney, Qanun, Violin, Rebab/Rababa, Bendir, Darbuka, Mezwed bagpipe, Kora, Balafon, Talking Drum, Djembe, Piano, acoustic/electric guitar, Bass guitar, Drum kit, Saxophone, Trumpet, Synthesizer, Sampler and Drum machine. Each maps to the broad source-family labels supported by the current classifier. This is an initial working vocabulary, not a claim that these labels are exhaustive, mutually exclusive or culturally equivalent. Preserve locally meaningful names and document ambiguous or hybrid cases in notes.

## 3. Recording-level provenance

Each source recording is identified by SHA-256 and partition. Record title, artist/performer, country, region, tradition, genre, subgenre, recording year, source reference and rights status. A source may have multiple segment annotations; those segments share one recording-level metadata record within the same partition.

## 4. Rights and research ethics

`unknown` is not a permission status. Use only material that the researcher owns or is authorized to analyze. Store a license/reference where applicable. Do not redistribute source audio merely because derived features are stored in TNMAA. Respect performer attribution, cultural context and any restrictions on traditional/community recordings.

## 5. Sampling and evaluation

Balance should be assessed at the independent-recording and performer/session level, not only by the number of segments. Avoid placing segments from the same source recording, performance session or near-duplicate master across training and external test. Keep the external test frozen and do not use it for model tuning.

## 6. Instrument recognition limits

Polyphonic full mixes often contain overlapping sources, effects and production layers. For instrument identification, prefer isolated stems, clear solo passages or carefully time-localized annotations. Record uncertainty and use `unknown` when the source cannot be confidently identified. Human review remains necessary.
