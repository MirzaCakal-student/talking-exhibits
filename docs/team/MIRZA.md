# MIRZA ČAKAL — retrieval pipeline i answerability klasifikator

> Lične upute za Mirzu i Mirzinog Claude-a. Razrađuje `TEAM_PLAN.md` §4.1. Pravila: `TEAM_PLAN.md` §1, `HANDOFF.md` §12. Ako se nešto kosi, važi `course/` → `TEAM_PLAN.md` → ovaj fajl.
>
> GitHub: `@MirzaCakal-student` · Lokalne bilješke: `study/mirza/` · Dnevnik sesija: dno ovog fajla.

---

## 1. Tvoja uloga u jednoj rečenici

Ti gradiš **NLP srž sistema**: od teksta izloška do odluke "odgovori / odbij". To je dio koji profesorica boduje kao "team-built NLP component", pa na odbrani moraš najbolje znati chunking, BM25, e5, cross-encoder, fine-tuning i prag.

## 2. Fajlovi koje posjeduješ

| Fajl | Šta radi | Status |
| --- | --- | --- |
| `pyproject.toml`, `uv.lock` | Zavisnosti (zajedničko, ali ti ih uređuješ) | ☑ |
| `src/talking_exhibits/data.py` | Učitavanje i validacija izložaka i pitanja | ☑ |
| `src/talking_exhibits/preprocess.py` | `normalize`, `strip_diacritics`, `split_sentences`, `chunk` | ☑ |
| `src/talking_exhibits/retrieval.py` | `bm25_search`, `e5_search`, keš embeddinga | ☑ |
| `src/talking_exhibits/answerability.py` | Klasifikator: trening i inferenca (poslije M3) | ☐ |
| `scripts/run_baselines.py` | B0, B1, B1b na val + izbor praga | ☑ kod (čeka prave podatke) |
| `scripts/train_classifier.py` + `notebooks/` | Fine-tuning na Colabu (poslije M3) | ☐ |
| `tests/test_data.py`, `tests/test_preprocess.py`, `tests/test_retrieval.py` | pytest | ☑ |

Tuđe fajlove (`data/exhibits/`, `data/questions/`, `evaluate.py`, ...) ne mijenjaš bez dogovora s vlasnikom.

## 3. Ovisnosti: šta čekaš i ko čeka tebe

| Čekaš od | Šta | Do kad |
| --- | --- | --- |
| Tarik | Konačan format JSON-a izložaka i prvi 2–3 izloška | 13.11 |
| Tarik | Šema `questions.csv` + validator | 14.11 |
| Kerim | `evaluate.py` (`refuse_metrics`) da B1 rezultati budu u istom formatu | 16.11 |

| Čeka tebe | Šta | Do kad |
| --- | --- | --- |
| Svi | `uv.lock` + `pytest` + `tests/` | **odmah** |
| Tarik | `load_exhibits` (njegov validator i `build_dataset.py` ga koriste) | 14.11 |
| Kerim | Predikcije B0/B1/B1b u `results/` za `evaluate_all.py` | 19.11 |

## 4. Zadaci do M3, korak po korak

### M-0 Zajednički setup (odmah, ~20 min)
1. `uv add --dev pytest`
2. `uv lock` pa `uv sync`
3. Napravi `tests/__init__.py` (prazan) i `tests/test_smoke.py` koji samo importuje `talking_exhibits`.
4. `uv run pytest` → mora proći.
5. Commit `pyproject.toml`, `uv.lock`, `tests/` i javi timu: "`git pull` + `uv sync`".

**Gotovo kad:** svi na svom računaru dobiju zelen `uv run pytest`.

### M-1 `data.py` (kasni, novi rok 14.11, ~2 h)
1. Konstante s obaveznim poljima: `EXHIBIT_FIELDS = ["id", "title", "lang", "text", "sources"]`, `QUESTION_COLUMNS` iz `HANDOFF.md` §5.2 (uključujući `source`).
2. `load_exhibits(dir) -> pd.DataFrame`: čita sve `*.json`, provjerava polja, `lang ∈ {bs, en}`, `text` nije prazan, `sources` je lista. Greška kaže **koji fajl i koje polje** (kao `collect.py` u Lab 01).
3. `load_questions(path) -> pd.DataFrame`: provjera kolona, prazni stringovi umjesto `NaN`.
4. Testovi s malim izmišljenim izlošcima u `tests/fixtures/` (ne pravi IBU tekstovi): ispravan fajl prolazi; fajl bez `sources` daje jasnu grešku; pogrešan `lang` daje grešku.

**Gotovo kad:** `uv run pytest tests/test_data.py` prolazi.
**Pitanje za odbranu:** zašto provjera kolona odmah na ulazu, a ne kasnije?

### M-2 `preprocess.py` (kasni, novi rok 14.11, ~3 h)
1. `normalize(text)`: lowercase, sređeni razmaci, **dijakritike se čuvaju** (č, ć, š, ž, đ nose značenje: *kuća* ≠ *kuca*).
2. `strip_diacritics(text)`: samo pomoćna, za mjerenje koliko pitanja nema dijakritike i za eksperiment.
3. `split_sentences(text)`: regex za kraj rečenice, pazi na skraćenice (npr., dr., god.).
4. `chunk(text, size=120, overlap=30)`: pasusi od cijelih rečenica, ~120 riječi, ~30 riječi preklapanja.
5. Testovi: nijedna rečenica nije izgubljena; overlap je tačan; kratak tekst daje 1 pasus; prazan tekst daje grešku.

**Gotovo kad:** testovi prolaze, a ručno si pogledao chunkove jednog Tarikovog izloška.
**Koncept:** sedmica 2 (tokenizacija, normalizacija, segmentacija rečenica).
**Pitanje za odbranu:** šta bi se desilo s BM25 da brišemo dijakritike u tekstu, a pitanja posjetilaca ih imaju?

### M-3 BM25 retrieval (rok 13.11 → realno 15.11, ~3 h)
1. Vlastita implementacija BM25 (`build_bm25_index`, `bm25_score`): IDF i prosječna dužina računaju se preko svih pasusa istog jezika, a pretražuju se samo pasusi **jednog** izloška.
2. `bm25_search(question, exhibit_id, lang, index, k=3)` vraća DataFrame (`passage_id`, `text`, `score`).
3. Tokenizacija ista za pitanje i pasus (koristi `normalize`).
4. Ručna provjera: 10 pitanja, je li pravi pasus u top-3. Zapiši rezultat u `study/mirza/LEARNING_LOG.md` (stvarni broj).

**Gotovo kad:** test na fixture izlošku + ručna provjera upisana.
**Koncepti:** TF-IDF (sedmica 7), BM25 (k1, b, normalizacija dužine), sedmica 13 (semantic search).

### M-4 Dense retrieval e5 (rok 19.11, ~3 h)
1. `sentence-transformers` + `intfloat/multilingual-e5-base`.
2. **Obavezni prefiksi:** `"query: "` za pitanje, `"passage: "` za pasus. Bez njih model radi lošije.
3. Normalizovani embeddingi → kosinusna sličnost = dot product.
4. Keš u `data/processed/embeddings_<exhibit>.npy` (nije u gitu).
5. Recall@3 za BM25 i e5 na **val**, samo answerable pitanja.

**Gotovo kad:** tabela Recall@3 (BM25 vs e5, po jeziku) iz stvarnog pokretanja.
**Pazi:** prvi download modela ~1 GB. Na CPU je spor, ali za ~300 pitanja je OK.

### M-5 `scripts/run_baselines.py`: B0, B1, B1b (rok 19.11, ~3 h)
1. B0: uvijek `answer`.
2. B1: `max BM25 score < prag → refuse`. Prag bira grid search na **val** i maksimizira refuse-F1 (koristi Kerimov `refuse_metrics`).
3. B1b: isto s e5 kosinusom.
4. Snimi predikcije `results/val_predictions_{b0,b1,b1b}.csv` (kolone dogovori s Kerimom: `qid, system, score, pred`) i `results/val_baselines.json`.
5. Tabela u terminalu. **Test set se NE dira.**

**Gotovo kad:** `uv run python scripts/run_baselines.py` od nule daje iste brojeve (seed 3004).
**Pitanje za odbranu:** zašto prag biramo na val, a ne na test? Šta bi bilo da biramo na test?

### M-6 Paper: Literature Review, tvoja polovina (rok 22.11)
Bar 4 izvora, svaki **otvoren i pročitan**, ubačen u Zotero:
- Robertson & Zaragoza (2009), BM25
- Karpukhin et al. (2020), DPR
- Wang et al. (2024), Multilingual E5
- Lewis et al. (2020), RAG
- Conneau et al. (2020), XLM-R
- Ljubešić & Lauc (2021), BERTić

Piši svojim riječima: šta rad radi, šta nalazi, kako se odnosi na nas. Claude smije objasniti rad, ali tekst u Google Docs pišeš ti, i to ide u AI_LOG.

### M-7 Pitanja (pisanje 16.11, provjera 19.11)
- 100 pitanja (50 BS, 50 EN) za izloške koje ti Tarik dodijeli, po `docs/annotation_guidelines.md`.
- Raspodjela: ~45 answerable, ~40 unanswerable_plausible, ~15 out_of_scope; ~10 BS pitanja bez dijakritika.
- Ti provjeravaš **Kerimova** pitanja (`checked_by = mirza`).
- **Pitanja pišeš sam.** Claude ih smije samo provjeriti (format, `answer_start`, da li klasa odgovara guidelinesu).

## 5. Checklist za M3 (tvoj dio)
- ☑ `uv.lock` i `pytest` u gitu
- ☑ `data.py` + testovi
- ☑ `preprocess.py` + testovi
- ☑ `retrieval.py` (BM25 + e5) + testovi
- ☐ `run_baselines.py` → B0, B1, B1b rezultati na val
- ☐ Recall@3 tabela
- ☑ README: sekcija "How to run" za tvoje skripte
- ☐ Literature Review: 4+ izvora
- ☐ 100 pitanja napisano, Kerimova provjerena
- ☐ AI_LOG i CONTRIBUTIONS upisani (sam)
- ☐ Znaš za 5 minuta objasniti: chunking → BM25 → prag → rezultat

## 6. Poslije M3 (24.11 → kraj)
1. `answerability.py` + `scripts/train_classifier.py`: XLM-R-base cross-encoder, `[CLS] pitanje [SEP] pasus [SEP]`, SQuAD 2.0 podskup (30–50k) + dodatni negativi + naš train. Postavke: `max_length=384`, lr 2e-5, batch 16, 2–3 epohe, warmup 10%, seed 3004.
2. Trening na **Colabu/Kaggleu** (tvoj AMD GPU nema CUDA). Notebook samo poziva `scripts/train_classifier.py`; logika je u `src/`. Model u `models/` (van gita), a README kaže kako se dobije.
3. Odluka na nivou izloška: `max p(answerable)` preko top-k pasusa, prag na val.
4. Ablacije: M-zs (samo SQuAD) za RQ3; opcionalno BERTić.
5. Zaključaj konfiguraciju → tek onda **jedno** pokretanje na testu (s Kerimom).
6. Paper: Methodology.

## 7. Šta moraš znati na odbrani
- Zašto cross-encoder, a ne bi-encoder (zajednička pažnja nad pitanjem i pasusom vs odvojeni vektori; brzina vs tačnost).
- BM25 formula: TF zasićenje (k1), normalizacija dužine (b), IDF.
- Zašto e5 treba `query:` / `passage:`.
- Zašto chunking s overlapom (odgovor ne smije pasti na granicu pasusa).
- Zašto se dijakritike čuvaju.
- Zašto prag na val, a izvještaj na test.
- Kako se iz SQuAD 2.0 prave parovi i zašto dodajemo out-of-scope negative.
- Kako se cijeli trening reproducira iz jedne komande.

## 8. Kako početi sesiju s Claude-om
1. `git pull` → `uv sync`
2. Pokreni Claude Code u repou. Ako je prva sesija, zalijepi `PROMPT_CLAUDE_CODE.md`.
3. Reci mu: *"Radim kao Mirza. Pročitaj `docs/team/MIRZA.md` i zadnji unos u dnevniku, pa predloži sljedeći zadatak."*
4. Na kraju: pregledaj `git diff`, upiši AI_LOG i CONTRIBUTIONS, pa **sam** `git add` / `commit` / `push`.

---

## Dnevnik sesija (handoff)

Najnoviji unos na vrhu. Piše Claude na kraju sesije (`TEAM_PLAN.md` §1.5).

### 2027-01-02 — zaštita finalnog testa, popravka i redizajn dema
- **Urađeno:** `scripts/run_classifier.py` prije finalnog testa provjerava odobrenja, prag, postavke, hash zaključanih fajlova i modela, i ne prepisuje postojeće rezultate (19 testova). U `val_classifier_m.json` i `val_classifier_m_zs.json` dodan je `model_sha256`.
- **Demo:** kad M odobri pasus, Qwen napiše kratku rečenicu, a ispod stoji izvor. Ako rečenica ima broj ili dužu riječ koje nema u pasusu, ili Ollama ne radi, prikaže se pasus. Kad izložak odbije pitanje, demo provjeri ostale izloške i ponudi do dva linka.
- **Redizajn:** četiri pitanja se smjenjuju na početnoj (po jedno iz svakog odjela), novi meni i footer, QR kodovi po grupama, pitanje prvo a tekst izloška sakriven, „O projektu" u footeru.
- **Stvarni rezultati:** 333 testa prolazi. Uživo s M i Qwenom: svih 8 pitanja s početne dobije odgovor. To je provjera dema, nije mjera sistema M. Test set nije pokrenut.
- **Poznata ograničenja:** M zavisi od formulacije („akademska godina" 0,79, „fakultetska godina" 0,08). Qwen griješi u gramatici i jednom je praksu pripisao pogrešnom odsjeku. Provjera riječi to ne hvata, zato je izvor uvijek vidljiv.
- **Nije provjereno:** pravi telefon, skeniranje QR kodova, štampanje. Bez Ollame je provjereno: pasus se prikaže, pitanje bez odgovora se odbije.
- **Sljedeće:** Tarik: oznake za 51 pitanje. Zatim kappa, Kerimov `--prepare` tek kad je ovaj PR spojen, odobrenja, test (B sistemi Kerim, M i M-zs Mirza). Mirza: dijagram za Methodology, video.
- **Blokade:** kappa čeka Tarikove oznake.
- **Cilj:** test i Results završeni do predaje 03.01.

### 2026-12-31 — Methodology u 02 Paper i README za klasifikator
- **Urađeno:** sekcija Methodology (3.1–3.9) upisana direktno u `02 Paper` na Driveu umjesto rezervisanog reda. AI nacrt po kodu u repou; Mirza ga tek treba pročitati i preraditi. PR #23 (val rezultati za M i M-zs) je mergan u `main`.
- **Provjereno prema kodu i podacima:** 24 teksta → 105 pasusa; 150 naših parova (69 answerable, 81 refuse; 77 BS, 73 EN); postavke treninga, BM25 i B2.
- **README:** dodana sekcija „M – Answerability classifier“ (priprema podataka, trening, prag na val, brza provjera bez GPU-a) i novi fajlovi u strukturi. M-zs ponovljen lokalno: iste odluke kao na Colabu.
- **Neusklađeno u paperu (nije mijenjano, tuđe sekcije):** Dataset (Tarik) i Introduction/Results (Kerim) još opisuju 200 pitanja, 8 izložaka i split 75/25/100, a klasifikator kao planiran. Methodology već koristi konačno stanje: 12 izložaka, 150/50/100.
- **Otvoreno:** izvor za Qwen 2.5 nije dodan u References (Kerim: provjeriti i dodati); AI_LOG i CONTRIBUTIONS redovi za 31.12. i vraćanje reda od 23.11.
- **Sljedeće:** Mirza čita Methodology i README; Kerimovi baseline-i i B2, zaključavanje, jedno pokretanje testa.
- **Cilj:** test 01.01., paper spreman za zajednički pregled 03.01.

### 2026-12-30/31 — trening M i M-zs na Colabu, prag na novom val
- **Urađeno:** oba modela istrenirana na Colabu (Tesla T4, `main` 0b90c4a, seed 3004, postavke iz notebooka: XLM-R base, 384, lr 2e-5, batch 16, 2 epohe). Split provjeren u ispisu: 6/2/4 izloška, 150/50/100 pitanja. Test set nije korišten.
- **Zamka:** ćelija 3 u `notebooks/train_colab.ipynb` još ima `--val-exhibits 1 --test-exhibits 4` (split za 8 izložaka). U Colabu je ručno zamijenjena sa `build_dataset.py --no-update-source`; poslije je ispravljena i u repou.
- **SQuAD val (2000 parova, prag 0,5):** M tačnost 0,764, F1(answerable) 0,778; M-zs 0,728 i 0,748.
- **Naš val (50 pitanja, prag biran na istim pitanjima):**

| Sistem | Prag | Refuse P | Refuse R | Refuse F1 | False refusal | F1 BS | F1 EN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B1 BM25 | 12,727 | 0,703 | 1,000 | 0,825 | 0,458 | 0,824 | 0,828 |
| B1b e5 | 0,8293 | 0,778 | 0,808 | 0,792 | 0,250 | 0,839 | 0,727 |
| M | 0,7443 | 0,800 | 0,769 | 0,784 | 0,208 | 0,815 | 0,750 |
| M-zs | 0,5149 | 0,778 | 0,808 | 0,792 | 0,250 | 0,846 | 0,741 |

- **Čitanje:** M na val nema bolji refuse-F1 od BM25. Ima najniži false refusal (5 od 24, BM25 11 od 24), ali propusti 6 od 26 pitanja koja treba odbiti (BM25 nijedno). Sva četiri sistema tačno odluče 39 od 50 pitanja, pa razlike u F1 ne treba tumačiti kao pobjedu. AUROC na val: BM25 0,859, M 0,838, e5 0,835, M-zs 0,830 (razlike su male). Bootstrap CI još nije izračunat. Sva četiri sistema tačno odbiju svih 7 out_of_scope pitanja; pogrešno odgovorena su samo `unanswerable_plausible`.
- **Napomena:** B1 i B1b su pokrenuti samo kao provjera u privremenoj kopiji `main`-a; baseline fajlovi u `results/` nisu mijenjani. Zvanično pokretanje je Kerimovo.
- **Sljedeće:** Kerim: B0/B1/B1b/B2 na novom val i `m`, `m_zs` u `RETRIEVAL_SCORE_SYSTEMS`; zatim tim zaključava konfiguraciju i pokreće test jednom; Mirza piše Methodology i README sekciju za klasifikator.
- **Gdje su modeli:** lokalno u `models/answerability-m` i `models/answerability-m-zs` (nisu u gitu), rezerva je ZIP `talking_exhibits_models_and_results.zip` na Mirzinom IBU Driveu. Val fajlovi za `m` i `m_zs` su u `results/`. M ponovljen lokalno na CPU: iste sve odluke kao na Colabu.
- **Blokade:** Kerimovi baseline-i (posebno B2) prije zaključavanja.
- **Cilj:** sve gotovo do 03.01.2027.

### 2026-12-16 — ispravke poslije Tarikovog pregleda (PR #19)
- **Urađeno:** zamijenjena out_of_scope pitanja q0224, q0248, q0249 (doslovno ista kao q0175, q0172, q0150) te q0250 i q0298 (gotovo ista kao q0174 i q0198), da isto pitanje ne bude i u trainu i u testu. `ibu_fenms`: imenovano svih šest odsjeka (šesti je građevinarstvo). `ibu_accreditation`: tekst sada kaže da stranica poimenično navodi dvije agencije. `answer_start` ponovo izračunat skriptom.
- **Provjera izvora (www.ibu.edu.ba, 16.12.2026):** stranica fakulteta ima šest linkova na odsjeke; stranica o akreditaciji kaže "three accreditations", a imenuje samo Agenciju (BiH) i BAC, treću ne navodi.
- **BS pitanja bez kvačica su namjerna** (`HANDOFF.md`: ~20% BS pitanja; `docs/annotation_guidelines.md` §5.6).
- **Stvarni rezultati:** 227 testova prolazi; validator javlja samo 100× prazan `checked_by`; tačnih duplikata pitanja nema. Novih eksperimenata nema.
- **Sljedeće:** merge PR #19; Tarik popunjava `checked_by` i pravi split 6/2/4; zatim trening M i M-zs na Colabu.
- **Blokade:** čeka se Tarikov split; trening treba GPU.

### 2026-12-15 — glavna metoda (kod), 4 izloška i 100 pitanja
- **Urađeno:**
  - **M1 (kod):** `src/talking_exhibits/answerability.py` (parovi iz naših pitanja, max preko top-k pasusa, izbor praga), `scripts/train_classifier.py` (XLM-R cross-encoder, PyTorch petlja, seed 3004, `--no-own` za M-zs), `scripts/run_classifier.py` (val predikcije u formatu baseline-a; test samo s `--final-test --threshold`), `notebooks/train_colab.ipynb`, `tests/test_answerability.py` (8 testova).
  - **M3 (dio):** `run_baselines.py` sada računa metrike preko `talking_exhibits.evaluate` i prag preko `answerability.choose_threshold`; rezultati na val su isti kao prije (provjereno: svi refuse P/R/F1 i false refusal identični).
  - **M2:** 4 izloška (`ibu_fenms`, `ibu_projects`, `ibu_erasmus`, `ibu_accreditation`, BS + EN, 315–389 riječi) iz stranica www.ibu.edu.ba pročitanih 15.12.2026, bez imena, telefona i mailova; 100 pitanja q0201–q0300 (44 answerable / 40 plausible / 16 out_of_scope; 50 BS / 50 EN; `source = llm_checked`).
- **Stvarni rezultati:** `uv run pytest` → 219 passed. Validator → samo 100× prazan `checked_by` (čeka Tarika). CPU smoke test treninga (64 SQuAD para, 1 epoha) prošao od treninga do val predikcija; brojevi iz smoke testa nisu rezultat i ne prijavljuju se.
- **Sljedeće:** Mirza pregleda svoje izloške i pitanja (AI nacrt); Tarik provjerava q0201–q0300 i pravi novi split na 12 izložaka; Mirza pokreće pravi trening M i M-zs na Colabu (`notebooks/train_colab.ipynb`) i `run_classifier.py` na novom val; README sekcija za klasifikator (poslije pulla, jer je Kerim mijenjao README).
- **Za Kerima:** `evaluate_all.py` računa AUROC samo za `b1_bm25` i `b1b_e5` (`RETRIEVAL_SCORE_SYSTEMS`); dodati `m` i `m_zs`, jer i oni imaju skor (veći = više za odgovor).
- **Blokade:** pravi trening treba GPU (Colab/Kaggle).

### 2026-11-26 — materijal za učenje odbrane
- **Urađeno:** lokalni `study/mirza/Mirza_odbrana_ucenje.pdf` (14 strana): koncepti korak po korak, BM25 rastavljen po riječima na stvarnim val pitanjima, zadaci za računanje rukom, govor od 1 i 3 minute, teška pitanja, samotest. Kod i podaci nisu mijenjani.
- **Stvarni rezultati:** novih eksperimenata nema; primjeri izračunati postojećim kodom na `data/` (npr. q0078 BM25 13.27, q0076 3.87).
- **Sljedeće:** vježbati §9–§11 naglas; poslije M3 klasifikator.
- **Blokade / čekam na:** nema.

### 2026-11-25 — pregled mog M3 dijela za odbranu (PDF)
- **Urađeno:** napravljen lokalni PDF `study/mirza/Mirza_M3_sta_sam_radio.pdf` (14 strana; nije u gitu): uloga, pipeline, mapa repoa, kod fajl po fajl, rezultati na val, ostali doprinosi, upotreba AI-a po AI_LOG-u, otvoreni zadaci, komande, pitanja za odbranu, Tarikov i Kerimov dio. Kod i podaci nisu mijenjani.
- **Stvarni rezultati:** `uv run pytest` → 211 passed (Mirzina 3 test fajla → 37 passed). Novih eksperimenata nema.
- **Sljedeće:** vježbati §9 PDF-a naglas, bez AI-a; poslije M3: moja 4 izloška i 100 pitanja, pa answerability klasifikator (XLM-R cross-encoder) i Methodology.
- **Blokade / čekam na:** nema.

### 2026-11-23 — završna provjera za M3 (repo i 02 Paper)
- **Urađeno:**
  - Repo na `main` (72b8b9d) provjeren: `uv run pytest` → 211 passed; validator → `OK (200 questions)`; split upisan u `questions.csv` (train 75 / val 25 / test 100); `results/metrics_val.md` odgovara `results/val_baselines.json`.
  - 02 Paper: napravljen kostur svih 11 obaveznih sekcija; upisana Mirzina polovina Literature Review i Tarikova polovina (doslovno iz njegovog dokumenta); citati ujednačeni u IEEE [1]–[13] (Tarik [1]–[7], Mirza [8]–[13]); Kerimov Introduction prenumerisan na isti sistem (SQuAD 2.0 [1], Kamath [2], Ji [4], XLM-R [12]); References ima svih 13 izvora.
- **Stvarni rezultati:** Cohen's kappa na 50 pitanja = 1.000 (3 klase i answer/refuse), iz `scripts/compute_kappa.py`. Paper navodi da su oznake pravljene uz pomoć LLM-a, pa to nije nezavisno ljudsko slaganje. AUROC iz `results/metrics_val.json`: BM25 0.922, e5 0.883.
- **Otvoreno poslije M3:** Abstract, Methodology, Discussion and Limitations i Conclusion; Mirzina 4 izloška i 100 pitanja (pa novi split na 12 izložaka); ljudska dvostruka anotacija za kappu; Zotero umjesto ručnih referenci; preformulacija q0040 i q0093 (Kerim).
- **Sljedeće (Mirza):** answerability klasifikator (XLM-R cross-encoder, SQuAD 2.0, Colab) i Methodology.

### 2026-11-22 — provjera Kerimovih pitanja i prvi baseline rezultati na val
- **Urađeno:** potvrđeni `docs/annotation_guidelines.md` (uz prijedlog pravila za da/ne pitanja u §5.10). Provjerena Kerimova pitanja q0001–q0100 (AI prvi prolaz + Mirzina provjera označenih i nasumičnih pitanja) i upisano `checked_by = mirza`; validator → `OK (200 questions)`. Lokalno napravljen split (plan B, `--val-exhibits 1 --test-exhibits 4`, seed 3004, bez upisa u CSV) i pokrenut `scripts/run_baselines.py` na val.
- **Stvarni rezultati (val, 25 pitanja iz 1 izloška, `ibu_about_programs`; prag biran na istim pitanjima, pa su brojevi optimistični):**
  - B0: refuse-F1 0.000
  - B1 BM25 (prag 7.98): refuse-F1 0.903 [95% CI 0.759–1.000], false refusal 0.273; BS 0.824 / EN 1.000
  - B1b e5 (prag 0.822): refuse-F1 0.889 [95% CI 0.727–1.000], false refusal 0.091; BS 0.833 / EN 0.933
  - Recall@3 = 1.000 za oba (izložak ima malo pasusa). CI su iz Kerimovog `evaluate_all.py` (bootstrap 1000, seed 3004).
- **Tumačenje:** intervali se preklapaju, pa se na 25 pitanja ne može reći da je jedan baseline bolji. BM25 odbija sve neodgovorive, ali i 3 od 11 odgovorivih; sva 3 su BS (q0076 prekratko pitanje; q0077 i q0080 drugi padež nego u tekstu, npr. "usmjeravanja" / "usmjeravanje"), jer BM25 nema lematizaciju. e5 odbija samo 1 odgovorivo, ali propusti 2 od 10 plausible pitanja.
- **Sljedeće:** Tarik upisuje split u `questions.csv` (isti seed i parametri → isti split); Kerim pokreće `evaluate_all.py` u `results/`; poslije M3: moja 4 izloška i 100 pitanja, pa klasifikator.
- **Blokade:** nema za M3.

### 2026-11-15 (3) — PR #1 merge-an, Mirzin kod spojen s main
- **Urađeno:** Mirza merge-ao Tarikov PR #1; svoj rad commitao na `mirza/retrieval-baselines` i povukao `main`. Konflikti u `pyproject.toml` i `uv.lock` riješeni Mirzinom verzijom. Fixture pitanja sad imaju autore iz tima, da ih Tarikov validator prihvata.
- **Stvarni rezultati:** `uv lock --check` uredan; `uv run pytest` → 53 passed; validator na fixture podacima → `OK (22 questions)`; na `data/` → `OK (0 questions)` (pitanja još nema).
- **Sljedeće:** push brancha i PR u `main`; ostalo po `docs/STATUS.md` §4.
- **Blokade / čekam na:** Tarik (izlošci, split), Kerim (guidelines, `evaluate.py`).

### 2026-11-15 (2) — pregled Tarikovog PR-a, status tima, priprema literature
- **Urađeno:** pregledan Tarikov PR #1 (validator pitanja, obrazac `questions.csv`, 16 testova); napisan `docs/STATUS.md` (stanje cijelog tima, šta fali za M3, ko šta radi). Za Literature Review otvoreno i provjereno 6 izvora (venue RAG rada potvrđen: NeurIPS 2020, vol. 33).
- **Stvarni rezultati:** nema novih (izložaka i pitanja i dalje nema).
- **Pitanja nisu pisana:** nema tekstova izložaka ni `annotation_guidelines.md`, a pravilo tima zabranjuje da ih piše Claude (otvorena odluka u `docs/STATUS.md` §5).
- **Sudar s PR #1:** `pyproject.toml`, `uv.lock`, `.gitignore`; postupak u `docs/STATUS.md` §3.
- **Sljedeće:** merge PR #1 → commit i push Mirzinog koda → tekstovi izložaka → pitanja → baseline na pravom val splitu.
- **Blokade / čekam na:** Tarik (izlošci, split), Kerim (guidelines, `evaluate.py`).

### 2026-11-15 — kod za M-0 do M-5 napisan i testiran na fixture podacima
- **Urađeno:** `uv.lock` + `pytest` (M-0); `data.py` (M-1); `preprocess.py` (M-2); `retrieval.py` s vlastitim BM25 i e5 pretragom + keš (M-3, M-4); `scripts/run_baselines.py` za B0/B1/B1b (M-5); `tests/` (37 testova prolazi) i izmišljeni fixture izlošci u `tests/fixtures/`; README "How to run". Uklonjen `rank-bm25` (ne koristi se).
- **Stvarni rezultati:** **nema rezultata na pravim podacima** (izlošci i pitanja još nisu u repou). Skripta je pokrenuta samo na 22 izmišljena fixture pitanja kao provjera da radi; ti brojevi se ne prijavljuju.
- **Odluke (upisane u HANDOFF §13):** BM25 pišemo sami, IDF preko svih pasusa istog jezika; format izloška `<id>_<lang>.json`.
- **Sljedeće:** (1) kad Tarik pošalje izloške i `data/processed/val.csv`: `uv run python scripts/run_baselines.py` i ručna provjera 10 pitanja; (2) zamijeniti lokalni `refuse_metrics` Kerimovim iz `evaluate.py`; (3) Mirza piše 100 pitanja i svoju polovinu Literature Review (izvori provjereni, bilješke u `study/mirza/LITERATURA.md`).
- **Blokade / čekam na:** Tarik (izlošci, šema pitanja, split), Kerim (`annotation_guidelines.md`, `evaluate.py`).
- **Ciljevi do M3 (23.11 08:00):** B0/B1/B1b i Recall@3 na pravom val splitu; 4+ izvora u paperu; 100 pitanja.

### 2026-11-12 — usklađivanje planova i lične upute
- **Urađeno:** HANDOFF.md i TEAM_PLAN.md usklađeni s `course/` (kolona `source`, `uv.lock`/`pytest`, ≥10 citata za finalni paper, nejasnoća oko sedmice 14, pravilo o handoffu). Napravljeni `docs/team/MIRZA.md`, `TARIK.md`, `KERIM.md`. Ažurirani `CLAUDE.md` i `PROMPT_CLAUDE_CODE.md`.
- **Stvarni rezultati:** nema (kod još nije pisan).
- **Sljedeće:** M-0 setup (`uv.lock`, `pytest`), pa M-1 `data.py` i M-2 `preprocess.py` do 14.11.
- **Blokade / čekam na:** Tarikov format JSON-a izložaka.
- **Ciljevi do M3:** B0/B1/B1b na val, Recall@3, 4 izvora, 100 pitanja.

### 2026-11-08 — uvodna sesija
- **Urađeno:** pročitan sav kontekst i `course/`; napravljen `study/mirza/`.
- **Stvarni rezultati:** nema.
- **Sljedeće:** M-1, M-2.
