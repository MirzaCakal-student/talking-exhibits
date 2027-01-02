"""Visitor copy and editorial question starters, independent of evaluation data."""

CONTENT = {
    "en": {
        "home": "Home", "about": "About", "qr_centre": "QR centre", "skip": "Skip to content",
        "navigation": "Main navigation",
        "hero": "Ask the exhibit.",
        "intro": "Ask about International Burch University in your own words. The answer comes from the exhibit text, and you see where.",
        "explore": "Explore the exhibits", "all": "Search all exhibits", "featured": "What would you like to know more about?",
        "example": "From the exhibit", "ask_this": "Ask this question", "examples": "Example questions by topic", "pause": "Pause", "play": "Play", "open": "Open exhibit", "other": "Other exhibits",
        "directory_intro": "Find an exhibit by title or topic, or browse the full collection.",
        "search": "Search exhibits", "search_hint": "For example: podcast, library",
        "no_results": "No exhibits match your search. Try a shorter or more general word.", "results": "Exhibits shown",
        "back": "All exhibits", "suggested": "Try a question",
        "grounding": "A language model writes the answer from the exhibit text. Check it against the source.",
        "show": "Show in the text", "marked": "The answer is marked in the exhibit text, along with the passage it comes from.",
        "passage_title": "This part of the text may help",
        "passage_hint": "The guide did not pick out an exact answer. Read this passage to check.",
        "source_label": "Source in the exhibit text",
        "elsewhere": "Another exhibit may have the answer:", "searching": "Checking the other exhibits…",
        "refusal_title": "No reliable answer",
        "refusal_hint": "Ask in another way, or try one of the questions below.",
        "error_title": "Question could not be processed", "retry": "Try again",
        "qr_intro": "Each code opens one exhibit in the selected language. Download the codes or print bilingual A4 posters.",
        "zip": "Download all QR codes", "all_posters": "View all A4 posters",
        "poster": "Bilingual A4 poster", "print": "Print / Save as PDF",
        "scan": "Scan to read the exhibit and ask a question.",
        "about_intro": "A guide that answers only from the exhibit text, and says so when the text has no answer.",
        "how": "How it works",
        "steps": (
            ("Searches", "It finds the three passages of the exhibit that are closest to your question."),
            ("Checks", "It judges whether they contain the answer. If not, it declines instead of guessing."),
            ("Answers", "A local language model writes a short answer, and the page shows its source."),
        ),
        "team": "Project team",
        "roles": ("Evaluation, language model baseline and demo", "Answerability classifier and retrieval", "Exhibit texts and question dataset"),
        "role_footer": "IT 3004, Introduction to Natural Language Processing",
        "text": "Read the full text", "js": "Enable JavaScript to submit a question.",
    },
    "bs": {
        "home": "Početna", "about": "O projektu", "qr_centre": "QR centar", "skip": "Preskoči na sadržaj",
        "navigation": "Glavna navigacija",
        "hero": "Pitajte izložak.",
        "intro": "Pitajte o Internacionalnom Burch univerzitetu svojim riječima. Odgovor dolazi iz teksta izloška, a vi vidite odakle.",
        "explore": "Istražite izloške", "all": "Pretražite sve izloške", "featured": "O čemu želite saznati više?",
        "example": "Iz izloška", "ask_this": "Postavi ovo pitanje", "examples": "Primjeri pitanja po temama", "pause": "Pauziraj", "play": "Pokreni", "open": "Otvori izložak", "other": "Ostali izlošci",
        "directory_intro": "Pronađite izložak po naslovu ili temi, ili pregledajte cijelu zbirku.",
        "search": "Pretražite izloške", "search_hint": "Na primjer: podcast, biblioteka",
        "no_results": "Nema izložaka koji odgovaraju pretrazi. Pokušajte s kraćom ili opštijom riječi.", "results": "Prikazani izlošci",
        "back": "Svi izlošci", "suggested": "Isprobajte pitanje",
        "grounding": "Odgovor piše jezički model na osnovu teksta izloška. Provjerite ga uz izvor.",
        "show": "Prikaži u tekstu", "marked": "U tekstu izloška označeni su odgovor i odlomak iz kojeg je izdvojen.",
        "passage_title": "Ovaj dio teksta bi mogao pomoći",
        "passage_hint": "Vodič nije izdvojio tačan odgovor. Pročitajte ovaj odlomak i provjerite.",
        "source_label": "Izvor u tekstu izloška",
        "elsewhere": "Odgovor možda ima drugi izložak:", "searching": "Provjeravam ostale izloške…",
        "refusal_title": "Nema sigurnog odgovora",
        "refusal_hint": "Pitajte drugačije ili izaberite jedno od pitanja ispod.",
        "error_title": "Pitanje nije obrađeno", "retry": "Pokušaj ponovo",
        "qr_intro": "Svaki kod otvara jedan izložak na odabranom jeziku. Preuzmite kodove ili odštampajte dvojezične A4 plakate.",
        "zip": "Preuzmite sve QR kodove", "all_posters": "Pogledajte sve A4 plakate",
        "poster": "Dvojezični A4 plakat", "print": "Štampaj / Sačuvaj kao PDF",
        "scan": "Skenirajte kod da pročitate tekst izloška i postavite pitanje.",
        "about_intro": "Vodič koji odgovara samo iz teksta izloška i kaže kad u tekstu nema odgovora.",
        "how": "Kako funkcioniše",
        "steps": (
            ("Traži", "Pronađe tri odlomka izloška koji su najbliži vašem pitanju."),
            ("Provjerava", "Procijeni ima li u njima odgovora. Ako nema, odbije pitanje umjesto da nagađa."),
            ("Odgovara", "Lokalni jezički model napiše kratak odgovor, a stranica pokaže izvor."),
        ),
        "team": "Projektni tim",
        "roles": ("Evaluacija, jezički model i demo", "Klasifikator odgovarljivosti i pretraga", "Tekstovi izložaka i skup pitanja"),
        "role_footer": "IT 3004, Uvod u obradu prirodnog jezika",
        "text": "Pročitaj cijeli tekst", "js": "Omogućite JavaScript za slanje pitanja.",
    },
}

TEAM = ("Kerim Hodžić", "Mirza Čakal", "Tarik Hadrović")

# Reading order of the collection. An exhibit without a topic is listed under "other".
TOPICS = (
    ({"en": "The university", "bs": "Univerzitet"}, ("ibu_about_programs", "ibu_accreditation", "ibu_projects")),
    ({"en": "Faculties", "bs": "Fakulteti"}, ("ibu_fenms", "ibu_fess", "ibu_feh")),
    ({"en": "Studying at IBU", "bs": "Studij na IBU-u"}, ("ibu_visitor_faq", "ibu_academic_calendar", "ibu_erasmus")),
    ({"en": "Campus life", "bs": "Život na kampusu"}, ("ibu_student_life", "ibu_kk_igman_burch", "ibu_podcast_media")),
)

# Homepage examples, one from each topic: exhibit, question, answer. Every answer is quoted from
# the exhibit text, and the demo with the classifier answered every question on 2 January 2027.
EXAMPLES = {
    "en": (
        ("ibu_about_programs", "Where is the university located?", "Ilidža, Sarajevo"),
        ("ibu_fess", "Which student clubs does the faculty have?", "IBU Diplomacy Club and Business Development Club"),
        ("ibu_visitor_faq", "Is there a student dormitory?", "a student dormitory for male students only"),
        ("ibu_kk_igman_burch", "When was the club founded?", "20 February 1970"),
    ),
    "bs": (
        ("ibu_about_programs", "Šta univerzitet naglašava u obrazovanju?", "samostalno razmišljanje, kreativnost i rješavanje problema"),
        ("ibu_fenms", "Kada je fakultet osnovan?", "2008. godine"),
        ("ibu_visitor_faq", "Ima li univerzitet studentski dom?", "studentski dom samo za mladiće"),
        ("ibu_kk_igman_burch", "U kojoj ligi se klub danas takmiči?", "A1 ligi"),
    ),
}

# One detail quoted from each exhibit text, shown in place of a photograph: (detail, meaning).
DETAILS = {
    "ibu_about_programs": {"en": ("Sarajevo", "the city of the university"), "bs": ("Sarajevo", "grad u kojem je univerzitet")},
    "ibu_accreditation": {"en": ("2020", "the year of the accreditation decision"), "bs": ("2020", "godina odluke o akreditaciji")},
    "ibu_projects": {"en": ("36", "completed projects"), "bs": ("36", "završenih projekata")},
    "ibu_fenms": {"en": ("2008", "the year the faculty was established"), "bs": ("2008", "godina osnivanja fakulteta")},
    "ibu_fess": {"en": ("3+2+3", "years in the three study cycles"), "bs": ("3+2+3", "godine u tri ciklusa studija")},
    "ibu_feh": {"en": ("T-Club", "one of four student clubs"), "bs": ("T-Club", "jedan od četiri studentska kluba")},
    "ibu_visitor_faq": {"en": ("200 euros", "the most you need for books and study materials"), "bs": ("200 eura", "najviše za knjige i materijal")},
    "ibu_academic_calendar": {"en": ("5 October", "the first day of classes"), "bs": ("05.10.", "prvi dan nastave")},
    "ibu_erasmus": {"en": ("2014", "the year the agreements were signed"), "bs": ("2014", "godina potpisivanja sporazuma")},
    "ibu_student_life": {"en": ("25+", "countries that students come from"), "bs": ("25+", "zemalja iz kojih dolaze studenti")},
    "ibu_kk_igman_burch": {"en": ("1970", "the year the club was founded"), "bs": ("1970", "godina osnivanja kluba")},
    "ibu_podcast_media": {"en": ("DCPR", "the department with the podcast studio"), "bs": ("DCPR", "odsjek u čijem je studiju podcast")},
}

# Written for visitors from the exhibit texts; no annotated questions are loaded.
SUGGESTIONS = {
    "ibu_about_programs": {"en": ("Which three faculties does the university have?", "Where is the university located?"), "bs": ("Koja tri fakulteta ima univerzitet?", "Gdje se nalazi univerzitet?", "Šta univerzitet naglašava u obrazovanju?")},
    "ibu_academic_calendar": {"en": ("When is the graduation ceremony?", "When is the scholarship exam held?"), "bs": ("Kada je ispit za stipendiju?", "Kada počinje nastava u zimskom semestru?", "Kada završava akademska godina?")},
    "ibu_accreditation": {"en": ("When did the ministry issue its decision?", "How many criteria did the university meet?"), "bs": ("Kada je ministarstvo donijelo odluku?", "Koliko je kriterija univerzitet ispunio?")},
    "ibu_erasmus": {"en": ("What does Key Action 1 cover?", "When were the agreements signed?"), "bs": ("Šta je Erasmus+?",)},
    "ibu_feh": {"en": ("What does T-Club do?",), "bs": ("Čime se bavi T-Club?",)},
    "ibu_fenms": {"en": (), "bs": ("Kada je fakultet osnovan?",)},
    "ibu_fess": {"en": ("Which departments does the faculty have?", "Which student clubs does the faculty have?"), "bs": ("Koji odsjeci postoje na fakultetu?", "Koji studentski klubovi postoje na fakultetu?")},
    "ibu_kk_igman_burch": {"en": ("When was the club founded?", "In which league does the club compete today?"), "bs": ("Kada je klub osnovan?", "Šta je klub osvojio?", "U kojoj ligi se klub danas takmiči?")},
    "ibu_podcast_media": {"en": ("Where can I listen to the podcast?",), "bs": ("Gdje mogu slušati podcast?",)},
    "ibu_projects": {"en": ("What is the budget of the SFFACCEL project?",), "bs": ("Koliki je budžet projekta SFFACCEL?",)},
    "ibu_student_life": {"en": ("When was Student Club Day 2026 held?",), "bs": ("Kada je održan Dan klubova 2026?",)},
    "ibu_visitor_faq": {"en": ("Is there a student dormitory?", "How much do books and study materials cost?", "What is the address of the university?"), "bs": ("Ima li univerzitet studentski dom?", "Koliko koštaju knjige?", "Koja je adresa univerziteta?")},
}
