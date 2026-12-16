GENRE_MAP: dict[str, str] = {
    # Фантастика
    "sf": "Научная фантастика",
    "sf_history": "Альтернативная история",
    "sf_action": "Боевая фантастика",
    "sf_epic": "Эпическая фантастика",
    "sf_heroic": "Героическая фантастика",
    "sf_detective": "Детективная фантастика",
    "sf_cyberpunk": "Киберпанк",
    "sf_space": "Космическая фантастика",
    "sf_social": "Социальная фантастика",
    "sf_horror": "Ужасы и мистика",
    "sf_humor": "Юмористическая фантастика",
    "sf_fantasy": "Фэнтези",
    "sf_postapocalyptic": "Постапокалипсис",
    "sf_litrpg": "ЛитРПГ",
    "popadanec": "Попаданцы",

    # Детективы и триллеры
    "detective": "Детектив",
    "det_classic": "Классический детектив",
    "det_police": "Полицейский детектив",
    "det_action": "Боевик",
    "det_irony": "Иронический детектив",
    "det_history": "Исторический детектив",
    "det_espionage": "Шпионский детектив",
    "det_crime": "Криминальный детектив",
    "det_political": "Политический детектив",
    "det_maniac": "Маньяки",
    "det_hard": "Крутой детектив",
    "thriller": "Триллер",

    # Проза
    "prose": "Проза",
    "prose_classic": "Классическая проза",
    "prose_history": "Историческая проза",
    "prose_contemporary": "Современная проза",
    "prose_counter": "Контркультура",
    "prose_rus_classic": "Русская классика",
    "prose_su_classics": "Советская классика",
    "prose_military": "Проза о войне",

    # Любовные романы
    "love": "Любовные романы",
    "love_contemporary": "Современные любовные романы",
    "love_history": "Исторические любовные романы",
    "love_detective": "Остросюжетные любовные романы",
    "love_short": "Короткие любовные романы",
    "love_erotica": "Эротика",
    "love_sf": "Любовное фэнтези",

    # Приключения
    "adventure": "Приключения",
    "adv_western": "Вестерн",
    "adv_history": "Исторические приключения",
    "adv_indian": "Приключения про индейцев",
    "adv_maritime": "Морские приключения",
    "adv_geo": "Путешествия и география",
    "adv_animal": "Природа и животные",

    # Детское
    "children": "Детская литература",
    "child_tale": "Сказка",
    "child_verse": "Детские стихи",
    "child_prose": "Детская проза",
    "child_sf": "Детская фантастика",
    "child_det": "Детские остросюжетные",
    "child_adv": "Детские приключения",
    "child_education": "Детская образовательная",

    # Поэзия и драматургия
    "poetry": "Поэзия",
    "dramaturgy": "Драматургия",

    # Старинное
    "antique": "Старинная литература",
    "antique_ant": "Античная литература",
    "antique_european": "Европейская старинная литература",
    "antique_russian": "Древнерусская литература",
    "antique_east": "Древневосточная литература",
    "antique_myths": "Мифы. Легенды. Эпос",

    # Наука, образование, техника
    "sci_history": "История",
    "sci_psychology": "Психология",
    "sci_culture": "Культурология",
    "sci_religion": "Религиоведение",
    "sci_philosophy": "Философия",
    "sci_politics": "Политика",
    "sci_business": "Деловая литература",
    "sci_juris": "Юриспруденция",
    "sci_linguistic": "Языкознание",
    "sci_medicine": "Медицина",
    "sci_phys": "Физика",
    "sci_math": "Математика",
    "sci_chem": "Химия",
    "sci_biology": "Биология",
    "sci_tech": "Технические науки",
    "sci_popular": "Научпоп",

    # Компьютеры и интернет
    "computers": "Околокомпьютерная литература",
    "comp_www": "Интернет",
    "comp_programming": "Программирование",
    "comp_hard": "Компьютерное железо",
    "comp_soft": "Программы",
    "comp_db": "Базы данных",
    "comp_osnet": "ОС и Сети",

    # Справочники, дом, религия, юмор
    "reference": "Справочники",
    "ref_encyc": "Энциклопедии",
    "ref_dict": "Словари",
    "ref_ref": "Справочники",
    "ref_guide": "Руководства",
    "home": "Дом и семья",
    "home_cooking": "Кулинария",
    "home_pets": "Домашние животные",
    "home_crafts": "Хобби и ремесла",
    "home_entertain": "Развлечения",
    "home_health": "Здоровье",
    "home_garden": "Сад и огород",
    "home_diy": "Сделай сам",
    "home_sport": "Спорт",
    "religion": "Религия и духовность",
    "religion_rel": "Религия",
    "religion_esoterics": "Эзотерика",
    "religion_self": "Самосовершенствование",
    "humor": "Юмор",
    "humor_anecdote": "Анекдоты",
    "humor_prose": "Юмористическая проза",
    "humor_verse": "Юмористические стихи",

    # Документальное
    "nonf_biography": "Биографии и мемуары",
    "nonf_publicism": "Публицистика",
    "nonf_criticism": "Критика",
    "design": "Искусство и дизайн",
    "music": "Музыка",
    "cine": "Кино и театр",
}

# Сгруппированный список для удобного выпадающего меню <optgroup>
GROUPED_GENRES: list[tuple[str, list[tuple[str, str]]]] = [
    ("Фантастика и фэнтези", [
        ("sf", "Научная фантастика"),
        ("sf_fantasy", "Фэнтези"),
        ("sf_space", "Космическая фантастика"),
        ("sf_history", "Альтернативная история"),
        ("sf_action", "Боевая фантастика"),
        ("sf_cyberpunk", "Киберпанк"),
        ("sf_postapocalyptic", "Постапокалипсис"),
        ("sf_litrpg", "ЛитРПГ"),
        ("popadanec", "Попаданцы"),
        ("sf_horror", "Ужасы и мистика"),
        ("sf_humor", "Юмористическая фантастика"),
    ]),
    ("Детективы и приключения", [
        ("detective", "Детектив (все)"),
        ("det_classic", "Классический детектив"),
        ("det_police", "Полицейский детектив"),
        ("det_action", "Боевик"),
        ("det_history", "Исторический детектив"),
        ("det_espionage", "Шпионский детектив"),
        ("thriller", "Триллер"),
        ("adventure", "Приключения"),
        ("adv_history", "Исторические приключения"),
    ]),
    ("Проза и классика", [
        ("prose_classic", "Классическая проза"),
        ("prose_rus_classic", "Русская классика"),
        ("prose_su_classics", "Советская классика"),
        ("prose_contemporary", "Современная проза"),
        ("prose_history", "Историческая проза"),
        ("prose_military", "Проза о войне"),
        ("love", "Любовные романы"),
        ("poetry", "Поэзия"),
    ]),
    ("Наука, IT и нон-фикшн", [
        ("sci_popular", "Научпоп"),
        ("sci_history", "История"),
        ("sci_psychology", "Психология"),
        ("sci_philosophy", "Философия"),
        ("sci_business", "Деловая литература"),
        ("comp_programming", "Программирование"),
        ("computers", "Компьютеры и IT"),
        ("nonf_biography", "Биографии и мемуары"),
        ("children", "Детская литература"),
        ("humor", "Юмор"),
    ]),
]


def format_genres(raw_genres: str) -> list[str]:
    """Превращает строку кодов 'sf_history, sf' в список ['Альтернативная история', 'Научная фантастика']."""
    if not raw_genres:
        return []
    result = []
    for code in raw_genres.split(","):
        clean_code = code.strip()
        if clean_code:
            result.append(GENRE_MAP.get(clean_code, clean_code))
    return result
