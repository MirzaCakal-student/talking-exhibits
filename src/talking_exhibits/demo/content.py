"""Visitor copy and editorial question starters, independent of evaluation data."""

CONTENT = {
    "en": {
        "home": "Home", "about": "About", "qr_centre": "QR centre", "skip": "Skip to content",
        "navigation": "Main navigation",
        "hero": "Ask the exhibit.",
        "intro": "Explore International Burch University through its exhibits. Every answer comes from the exhibit text, and the guide shows you where.",
        "explore": "Explore the exhibits", "all": "Search all exhibits", "featured": "What would you like to know more about?",
        "example": "From the exhibit", "examples": "Choose a question", "open": "Open exhibit", "other": "Other exhibits",
        "directory_intro": "Find an exhibit by title or topic, or browse the full collection.",
        "search": "Search exhibits", "search_hint": "For example: podcast, library",
        "no_results": "No exhibits match your search. Try a shorter or more general word.", "results": "Exhibits shown",
        "back": "All exhibits", "suggested": "Try a question",
        "grounding": "Answers are based on the text of this exhibit.",
        "show": "Show in the text", "marked": "The answer is marked in the exhibit text, along with the passage it comes from.",
        "refusal_title": "No supported answer found",
        "refusal_hint": "Try asking about one specific detail, or read the exhibit text.",
        "error_title": "Question could not be processed", "retry": "Try again",
        "qr_intro": "Each code opens one exhibit in the selected language. Download the codes or print bilingual A4 posters.",
        "zip": "Download all QR codes", "all_posters": "View all A4 posters",
        "poster": "Bilingual A4 poster", "print": "Print / Save as PDF",
        "scan": "Scan to read the exhibit and ask a question.",
        "about_intro": "Talking Exhibits is a Natural Language Processing course project at International Burch University. It studies when an exhibit guide can answer a visitor’s question using its source text and when it should decline.",
        "how": "How it works",
        "method": "The demo searches passages from the selected exhibit in your chosen language. The local language model returns a span from those passages when it finds support, or declines when the text is insufficient.",
        "team": "Project team",
        "roles": ("Evaluation, language model baseline and demo", "Answerability classifier and retrieval", "Exhibit texts and question dataset"),
        "role_footer": "IT 3004, Introduction to Natural Language Processing",
        "text": "Exhibit text", "js": "Enable JavaScript to submit a question.",
    },
    "bs": {
        "home": "Početna", "about": "O projektu", "qr_centre": "QR centar", "skip": "Preskoči na sadržaj",
        "navigation": "Glavna navigacija",
        "hero": "Pitajte izložak.",
        "intro": "Upoznajte Internacionalni Burch univerzitet kroz njegove izloške. Svaki odgovor dolazi iz teksta izloška, a vodič vam pokazuje gdje piše.",
        "explore": "Istražite izloške", "all": "Pretražite sve izloške", "featured": "O čemu želite saznati više?",
        "example": "Iz izloška", "examples": "Izaberite pitanje", "open": "Otvori izložak", "other": "Ostali izlošci",
        "directory_intro": "Pronađite izložak po naslovu ili temi, ili pregledajte cijelu zbirku.",
        "search": "Pretražite izloške", "search_hint": "Na primjer: podcast, biblioteka",
        "no_results": "Nema izložaka koji odgovaraju pretrazi. Pokušajte s kraćom ili opštijom riječi.", "results": "Prikazani izlošci",
        "back": "Svi izlošci", "suggested": "Isprobajte pitanje",
        "grounding": "Odgovori se zasnivaju na tekstu ovog izloška.",
        "show": "Prikaži u tekstu", "marked": "U tekstu izloška označeni su odgovor i odlomak iz kojeg je izdvojen.",
        "refusal_title": "Nema potvrđenog odgovora",
        "refusal_hint": "Pitajte za jedan konkretan podatak ili pročitajte tekst izloška.",
        "error_title": "Pitanje nije obrađeno", "retry": "Pokušaj ponovo",
        "qr_intro": "Svaki kod otvara jedan izložak na odabranom jeziku. Preuzmite kodove ili odštampajte dvojezične A4 plakate.",
        "zip": "Preuzmite sve QR kodove", "all_posters": "Pogledajte sve A4 plakate",
        "poster": "Dvojezični A4 plakat", "print": "Štampaj / Sačuvaj kao PDF",
        "scan": "Skenirajte kod da pročitate tekst izloška i postavite pitanje.",
        "about_intro": "Talking Exhibits je projekat iz obrade prirodnog jezika na Internacionalnom Burch univerzitetu. Istražuje kada vodič kroz izložbu može odgovoriti na pitanje posjetioca na osnovu izvornog teksta i kada treba odbiti odgovor.",
        "how": "Kako funkcioniše",
        "method": "Demo pretražuje odlomke odabranog izloška na izabranom jeziku. Lokalni jezički model vraća dio teksta koji podržava odgovor ili odbija odgovor ako nema dovoljno informacija.",
        "team": "Projektni tim",
        "roles": ("Evaluacija, jezički model i demo", "Klasifikator odgovarljivosti i pretraga", "Tekstovi izložaka i skup pitanja"),
        "role_footer": "IT 3004, Uvod u obradu prirodnog jezika",
        "text": "Tekst izloška", "js": "Omogućite JavaScript za slanje pitanja.",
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

# Homepage examples: exhibit, question, answer. Every answer is quoted from the exhibit text,
# and the local model returned exactly these answers when they were tried on 30 December 2026.
EXAMPLES = {
    "en": (
        ("ibu_feh", "What does T-Club do?", "T-Club brings together students interested in theatre, acting and performance."),
        ("ibu_projects", "How many projects are ongoing?", "Eight projects are listed as ongoing."),
        ("ibu_erasmus", "What does Key Action 1 cover?", "Key Action 1 covers the learning mobility of individuals."),
    ),
    "bs": (
        ("ibu_kk_igman_burch", "Kada je klub osnovan?", "20.02.1970. godine"),
        ("ibu_feh", "Čime se bavi T-Club?", "T-Club okuplja zainteresovane za pozorište, glumu i scensko izražavanje."),
        ("ibu_accreditation", "Kada je ministarstvo donijelo odluku?", "20. januara 2020. godine"),
    ),
}

# One detail quoted from each exhibit text, shown in place of a photograph: (detail, meaning).
DETAILS = {
    "ibu_about_programs": {"en": ("PhD", "the highest of three study levels"), "bs": ("PhD", "najviši od tri nivoa studija")},
    "ibu_accreditation": {"en": ("2020", "the year of the accreditation decision"), "bs": ("2020", "godina odluke o akreditaciji")},
    "ibu_projects": {"en": ("36", "completed projects"), "bs": ("36", "završenih projekata")},
    "ibu_fenms": {"en": ("2008", "the year the faculty was established"), "bs": ("2008", "godina osnivanja fakulteta")},
    "ibu_fess": {"en": ("3+2+3", "years in the three study cycles"), "bs": ("3+2+3", "godine u tri ciklusa studija")},
    "ibu_feh": {"en": ("T-Club", "one of four student clubs"), "bs": ("T-Club", "jedan od četiri studentska kluba")},
    "ibu_visitor_faq": {"en": ("Wi-Fi", "free for students and visitors"), "bs": ("Wi-Fi", "besplatan za studente i posjetioce")},
    "ibu_academic_calendar": {"en": ("5 October", "the first day of classes"), "bs": ("05.10.", "prvi dan nastave")},
    "ibu_erasmus": {"en": ("2014", "the year the agreements were signed"), "bs": ("2014", "godina potpisivanja sporazuma")},
    "ibu_student_life": {"en": ("25+", "countries that students come from"), "bs": ("25+", "zemalja iz kojih dolaze studenti")},
    "ibu_kk_igman_burch": {"en": ("1970", "the year the club was founded"), "bs": ("1970", "godina osnivanja kluba")},
    "ibu_podcast_media": {"en": ("DCPR", "the department with the podcast studio"), "bs": ("DCPR", "odsjek u čijem je studiju podcast")},
}

# Written for visitors from the exhibit texts; no annotated questions are loaded.
SUGGESTIONS = {
    "ibu_about_programs": {"en": ("Which three faculties does the university have?",), "bs": ("Koja tri fakulteta ima univerzitet?",)},
    "ibu_academic_calendar": {"en": ("When is the graduation ceremony?", "When is the scholarship exam held?"), "bs": ("Kada je dodjela diploma?", "Kada je ispit za stipendiju?")},
    "ibu_accreditation": {"en": ("When did the ministry issue its decision?", "How many criteria did the university meet?"), "bs": ("Kada je ministarstvo donijelo odluku?", "Koliko je kriterija univerzitet ispunio?")},
    "ibu_erasmus": {"en": ("What does Key Action 1 cover?",), "bs": ("Šta obuhvata prva ključna aktivnost?", "Koja kancelarija daje informacije o Erasmus+ programu?")},
    "ibu_feh": {"en": ("What does T-Club do?",), "bs": ("Čime se bavi T-Club?",)},
    "ibu_fenms": {"en": ("When was the faculty established?",), "bs": ("Kada je fakultet osnovan?",)},
    "ibu_fess": {"en": ("Are internships mandatory?",), "bs": ("Da li je praksa obavezna?",)},
    "ibu_kk_igman_burch": {"en": ("When was the club founded?", "In which league does the club play?"), "bs": ("Kada je klub osnovan?", "U kojoj ligi igra klub?")},
    "ibu_podcast_media": {"en": ("Where can I listen to the podcast?",), "bs": ("Gdje mogu slušati podcast?",)},
    "ibu_projects": {"en": ("What is the budget of the SFFACCEL project?",), "bs": ("Koliki je budžet projekta SFFACCEL?",)},
    "ibu_student_life": {"en": ("When was Student Club Day 2026 held?",), "bs": ("Kada je održan Dan klubova 2026?",)},
    "ibu_visitor_faq": {"en": ("How much do books cost?", "What is the address of the university?"), "bs": ("Koliko koštaju knjige?", "Koja je adresa univerziteta?")},
}
