"""
DBD Match Scoreboard — строки интерфейса и T().
"""
# Импортируем STATE через функцию чтобы избежать циклического импорта
_get_state = None  # устанавливается в match_server.py

STRINGS = {
    "ru": {
        "theme_label": "Тема приложения:",
        "app_lang_label": "Язык интерфейса:",
        "widget_lang_label": "Язык виджета:",

        "tab_match": "Матч",
        "tab_sets": "Сеты",
        "tab_teams": "Команды",
        "tab_appearance": "Оформление",
        "tab_icons": "Иконки",

        "tournament_label": "Название турнира:",
        "format_label": "Формат серии:",
        "custom_label": "Свой:",
        "show_picks_label": "Показывать в ротации, кто выбрал убийцу / кто на нём играет",

        "banner_no_sets": "⚠ Не настроены сеты — заполните убийц на вкладке «Сеты»",
        "banner_no_teams": "ℹ Не настроены команды (можно пропустить)",

        "start_match_button": "Матч начался",
        "match_started_status": "✓ Матч идёт — ввод результатов разблокирован",
        "match_not_started_status": "Заполните все сеты, затем нажмите «Матч начался»",

        "display_override_label": "Показ в виджете:",
        "set_word": "Сет:",
        "side_word": "Сторона:",
        "auto_word": "Авто",

        "live_panel_title": "Текущий сет",
        "no_active_set": "Нет активного сета",
        "killer_word": "Убийца:",
        "player_word": "Игрок:",
        "result_group": "Результат",
        "full_wipe_label": "4K (полный вайп)",
        "stages_label": "Стейты (0-11):",
        "fresh_label": "Свежих крюков (0-4):",
        "gens_label": "Генераторов цело (0-5):",
        "entered_label": "Результат внесён",
        "winner_label": "Победитель сета:",
        "winner_none": "—",
        "active_side_label": "Сейчас играет:",

        "score_template": "{a}  {sa} : {sb}  {b}    |    Сет {cur}/{bo}",

        "set_n": "Сет {n}",
        "picked_by_label": "Сет выбрала:",
        "first_label": "Первой играет:",
        "autofill_button": "Авто-расстановка пиков",
        "first_picker_label": "Кто выбирает первым:",
        "skip_word": "—",

        "team_label": "Команда {x}",
        "name_label": "Название:",
        "color_label": "Цвет:",
        "roster_label": "Состав (макс. 12):",
        "add_player_button": "+ Добавить игрока",
        "sub_label": "Саб",
        "remove_label": "✕",
        "roster_limit_note": "Достигнут лимит составов — 12 игроков.",

        "bg_color_label": "Цвет фона карточки:",
        "bg_opacity_label": "Прозрачность карточки:",
        "bg_image_label": "Фоновое изображение (за карточкой):",
        "bg_upload_button": "Загрузить...",
        "bg_clear_button": "Очистить",
        "bg_image_none": "(не задано)",

        "portrait_group": "Портрет и иконка убийцы",
        "bottom_plate_group": "Нижняя плашка",
        "portrait_side_label": "Расположение:",
        "side_left": "Слева",
        "side_right": "Справа",
        "portrait_gap_label": "Расстояние до карточки (px):",

        "icon_style_group": "Иконки убийц",
        "icon_bg_toggle_label": "Добавлять фон под иконку",
        "icon_bg_opacity_label": "Прозрачность фона иконки:",

        "icons_folder_group": "Папка с иконками",
        "icons_folder_hint": "Для кастомных иконок укажите папку с PNG-файлами. Файлы должны иметь аналогичные названия убийц (например K01_TheTrapper_Portrait.png).",
        "icons_folder_builtin": "Используется встроенная папка assets/icons",
        "icons_folder_custom": "Пользовательская папка:",
        "icons_folder_browse": "Выбрать папку...",
        "icons_folder_reset": "Сбросить (встроенная)",
        "icons_count": "Найдено убийц: {n}",
        "icons_list_title": "Сопоставленные иконки:",

        "preset_save": "Сохранить как пресет",
        "preset_load": "Загрузить",
        "preset_delete": "Удалить",
        "preset_saved": "Пресет «{name}» сохранён",
        "preset_name_prompt": "Название пресета:",
        "preset_empty_name": "Укажи название пресета.",
        "presets_group": "Сохранённые пресеты команд",

        "killer_not_set": "не выбран убийца",
        "bg_group": "Фон карточки",

        "use_color_label": "Использовать цвет команды",
        "captain_label": "Капитан",

        "show_all_killers_label": "Показывать в ротации список убийц турнира",

        "replay_label": "Переигровка",
        "replay_badge": "[Переигровка]",
        "match_ended_button": "Матч окончен",

        "bg_image_opacity_label": "Прозрачность изображения:",
        "bg_image_cover_portrait_label": "Распространять изображение на портрет",
        "bg_image_hint": "Рекомендуемый размер: не менее 800×400px (горизонтальное изображение)",

        "icon_color_label": "Цвет фона иконки:",

        "overlay_group": "Плашка убийцы/игрока (на портрете)",
        "overlay_color_label": "Цвет фона плашки:",
        "overlay_opacity_label": "Прозрачность плашки:",
        "overlay_scale_label": "Масштаб текста (%):",

        "wincon_group": "Окно ВИНКОН",
        "wincon_diamond_use_team_color": "Ромбик — цвет команды",
        "wincon_diamond_visible_label": "Показывать ромбик",
        "wincon_diamond_color_label": "Цвет ромбика:",
        "wincon_border_color_label": "Цвет рамки:",
        "wincon_border_opacity_label": "Прозрачность рамки:",

        "label_case_group": "Регистр надписей «Бо/Сет»",
        "label_case_title": "Бо / Сет",
        "label_case_lower": "бо / сет",
        "label_case_upper": "БО / СЕТ",

        "tab_extra": "Дополнительно",
        "tab_history": "История",
        "tab_winstreak": "Винстрик",
        "tab_attempts": "Попытки",

        "widget_lang_label": "Язык виджета:",
        "open_browser_btn": "🌐 Открыть виджет",
        "obs_connected": "OBS: подключён ({n})",
        "obs_disconnected": "OBS: не подключён",
        "copy_obs_url_btn": "📋 Ссылка для OBS",
        "copy_obs_url_copied": "✓ Скопировано!",
        "overlay_mode_label": "Режим оверлея:",
        "overlay_tournament": "Турнир",
        "overlay_winstreak": "Винстрик",
        "overlay_scrims": "Скримы",

        "tab_scrims": "Игры",

        "scrims_format_type_label": "Формат игры:",
        "scrims_killer_scrims": "Скримы на убийце",
        "scrims_survivor_scrims": "Скримы на выживших",
        "scrims_pugs_label": "Паги",
        "scrims_game_format_label": "Формат игры:",
        "scrims_balance_label": "Баланс:",
        "scrims_opponent_label": "Против кого:",
        "scrims_killer_label": "Убийца:",
        "scrims_nick_label": "Ник игрока:",
        "scrims_show_overlay_label": "Показывать плашку под портретом",
        "scrims_widget_lang_label": "Язык виджета:",

        "scrims_opponent_border_label": "Рамка вокруг строки «против кого»",
        "scrims_border_color_label": "Цвет рамки:",
        "scrims_border_opacity_label": "Прозрачность рамки:",
        "scrims_fill_color_label": "Цвет заливки:",
        "scrims_fill_opacity_label": "Прозрачность заливки:",

        "scrims_text_scale_group": "Масштаб текста (Скримы / Паги)",
        "scrims_ts_format": "Формат игры:",
        "scrims_ts_balance": "Баланс:",
        "scrims_ts_opponent": "Против кого:",

        "rotation_plate_hidden_scrims_label": "Скрыть нижнюю плашку в Скримах/Пагах",
        "rotation_plate_hidden_ws_label_fixed": "Скрыть нижнюю плашку в Винстрике",

        "portrait_scale_label": "Масштаб портрета убийцы (%):",

        "widget_width_label": "Размер виджета (px):",
        "rotation_plate_width_label": "Ширина нижней плашки (%):",

        "bg_gradient_group": "Градиент фона",
        "bg_gradient_enabled": "Включить градиент",
        "bg_gradient_type_color": "Два цвета",
        "bg_gradient_type_transparent": "Цвет → прозрачность",
        "bg_gradient_color2_label": "Второй цвет:",
        "bg_gradient_direction_label": "Направление:",
        "bg_gradient_to_bottom": "Сверху вниз",
        "bg_gradient_to_top": "Снизу вверх",
        "bg_gradient_to_right": "Слева направо",
        "bg_gradient_to_left": "Справа налево",

        "custom_font_group": "Пользовательский шрифт",
        "custom_font_enabled": "Использовать свой шрифт",
        "custom_font_load": "Загрузить .ttf/.otf",
        "custom_font_current": "Текущий: ",
        "custom_font_none": "не загружен",
        "custom_font_clear": "Сбросить",

        "tab_help": "Справка",

        "help_about_title": "О программе",
        "help_about_text": "DBD Jesus Tools v. 1.1\nАвторы: wydeka, Monroe\n\nОверлей для стримов Dead by Daylight.",
        "help_modes_title": "Режимы оверлея",
        "help_modes_text": (
            "Турнир — отображение матча между двумя командами. "
            "Настройте команды, сеты и начните матч.\n\n"
            "Винстрик — отображение серии побед. "
            "Создайте стрик, добавляйте победы, программа хранит рекорды.\n\n"
            "Скримы/Паги — для тренировочных игр. "
            "Укажите формат, баланс и оппонента."
        ),
        "help_hotkeys_title": "Советы",
        "help_hotkeys_text": (
            "• Браузер-источник в OBS: нажмите '📋 Ссылка для OBS' и вставьте в OBS\n"
            "• Комментарии можно ограничить по режиму (Турнир / Винстрик / Скримы)\n"
            "• История матчей сохраняется в match_history.json\n"
            "• Винстрики сохраняются в winstreak_data.json\n"
            "• Кастомные иконки убийц — укажите папку в разделе 'Иконки'"
        ),

        "ws_wr_plate_group": "Оформление плашки WR/PB",
        "ws_label_font_group": "Шрифт плашки WR/PB",
        "ws_lf_label_size": "Лейбл — размер шрифта:",
        "ws_lf_label_bold": "Лейбл — жирный",
        "ws_lf_label_mono": "Лейбл — моноширинный",
        "ws_lf_value_size": "Значение — размер шрифта:",
        "ws_lf_value_bold": "Значение — жирный",
        "ws_lf_value_mono": "Значение — моноширинный",

        "scrims_vs_label": "против",

        "ws_create_button": "Создать стрик",
        "ws_active_label": "Активный стрик:",
        "ws_no_streaks": "Нет стриков — создайте первый",
        "ws_name_label": "Название стрика:",
        "ws_side_label": "Сторона:",
        "ws_side_killer": "Киллер",
        "ws_side_survivor": "Выживший",
        "ws_killer_label": "Убийца:",
        "ws_wr_label": "Мировой рекорд:",
        "ws_current_score_label": "Текущий счёт:",
        "ws_personal_best_label": "Личный рекорд:",
        "ws_add_win_button": "Добавить победу",
        "ws_reset_button": "Обнулить счёт",
        "ws_delete_streak": "Удалить стрик",
        "ws_dialog_title": "Создать стрик",
        "ws_delete_confirm": "Удалить стрик «{name}»? Все попытки будут потеряны.",

        "attempts_empty": "Нет записанных попыток",
        "attempts_delete": "Удалить",

        "ws_appearance_wr_group": "Плашка WR / Personal Best",
        "ws_wr_border_color": "Цвет рамки:",
        "ws_wr_border_opacity": "Прозрачность рамки:",
        "ws_wr_fill_color": "Цвет заливки:",
        "ws_wr_fill_opacity": "Прозрачность заливки:",
        "ws_text_scale_group": "Масштаб текста (Винстрик)",
        "ws_ts_name": "Название стрика:",
        "ws_ts_killer": "Убийца + счёт:",
        "ws_ts_wr": "Плашка WR/PB:",

        "ws_label_style_group": "Стиль надписей WR/PB",
        "ws_label_short": "МР / ЛП",
        "ws_label_full": "Мировой Рекорд / Лучший предыдущий",
        "ws_label_lower": "мировой рекорд / лучший предыдущий",

        "rotation_plate_hidden_label": "Скрыть нижнюю плашку (все режимы)",
        "rotation_plate_hidden_ws_label": "Скрыть нижнюю плашку в Винстрике",

        "ws_widget_lang_label": "Язык виджета:",

        "history_empty": "История матчей пуста",
        "history_delete": "Удалить",
        "history_export": "Подготовить",
        "history_clear_all": "Очистить всё",
        "history_details_title": "Детали матча",
        "history_match_time_label": "Время матча:",

        "export_window_title": "Результат матча для публикации",
        "export_copy_button": "Скопировать всё",
        "export_copied": "Скопировано!",
        "export_settings_group": "Включить в результат:",
        "export_include_datetime": "Дата и время",
        "export_include_tournament": "Название турнира",
        "export_include_score": "Итоговый счёт",
        "export_include_set_details": "Детали каждого сета (убийца, пик, первый)",
        "export_include_results": "Результаты команд (стейты/фреши/gens)",
        "export_include_players": "Имена игроков на убийце",
        "export_include_winner": "Победитель каждого сета",
        "export_date_format_label": "Формат даты:",
        "export_date_numeric": "12.06.2025",
        "export_date_text": "12th June 2025",
        "export_regenerate": "Обновить",

        "tiebreaker_word": "Tiebreaker",
        "pick_word_export": "Pick",
        "first_word_export": "First",
        "win_marker": "WIN",
        "comments_group": "Комментарии в ротации нижней плашки",
        "comment_modes_label": "Режимы отображения:",
        "comment_text_label": "Текст:",
        "comment_lifetime_label": "Время показа (сек):",
        "add_comment_button": "+ Добавить комментарий",

        "icons_refresh_button": "Обновить список",

        "text_scale_group": "Масштаб текста",
        "ts_tournament_label": "Название турнира:",
        "ts_format_label": "Строка Бо/Сет:",
        "ts_teams_label": "Команды + счёт:",
        "ts_wincon_label": "Надпись ВИНКОН:",

        "rotation_height_label": "Высота нижней плашки (px):",

        "icon_inherit_bg_label": "Использовать фон карточки под иконкой",

        "overlay_show_team_label": "Показывать название команды после ника",
        "overlay_team_custom_label": "Текст названия (пусто = авто):",

        "next_set_button": "Следующий сет",
        "sets_finished_button": "Сеты закончились",

        "match_ended_hint": "⚠ Все сеты и результаты будут очищены",
        "match_ended_confirm": "⚠ Нажмите ещё раз для подтверждения",

        "shadow_group": "Тень карточки",
        "shadow_enabled_label": "Включить тень",
        "shadow_intensity_label": "Интенсивность тени:",

        "score_gap_label": "Расстояние цифр от названий (px):",
        "score_gap_reset": "Стандартное",

        "wincon_fill_color_label": "Цвет заливки рамки Винкон:",
        "wincon_fill_opacity_label": "Прозрачность заливки:",

        "wincon_diamond_team_color_label": "Использовать цвет команды",
        "wincon_diamond_visible_label": "Показывать ромб Винкон",
        "wincon_diamond_color_label": "Цвет ромба:",
        "wincon_border_color_label": "Цвет рамки:",
        "wincon_border_opacity_label": "Прозрачность рамки:",

        "label_case_label": "Регистр надписей:",
        "label_case_title": "Бо / Сет",
        "label_case_upper": "БО / СЕТ",
        "label_case_lower": "бо / сет",

        "ws_wr_border_color_label": "Цвет рамки:",
        "ws_wr_border_opacity_label": "Прозрачность рамки:",
        "ws_wr_fill_color_label": "Цвет заливки:",
        "ws_wr_fill_opacity_label": "Прозрачность заливки:",
        "ws_wr_border_color": "Цвет рамки WR/PB",
        "ws_wr_fill_color": "Цвет заливки WR/PB",

        "comment_modes_label": "Режимы отображения:",

        "appearance_presets_group": "Пресеты оформления",
        "appearance_preset_select": "Загрузить пресет:",
        "appearance_preset_load": "Загрузить",
        "appearance_preset_delete": "Удалить",
        "appearance_preset_name": "Название пресета:",
        "appearance_preset_save": "Сохранить",
        "appearance_preset_name_empty": "Введите название пресета",
        "appearance_preset_confirm_delete": "Удалить пресет {name}?",
        "overlay_align_label": "Выравнивание текста:",
        "overlay_show_team_label": "Показывать название команды",
        "overlay_team_custom_label": "Своё название (необязательно):",
        "overlay_killer_bottom_label": "Сдвигать название убийцы вниз, если нет ника",
    },
    "en": {
        "theme_label": "App theme:",
        "app_lang_label": "Interface language:",
        "widget_lang_label": "Widget language:",

        "tab_match": "Match",
        "tab_sets": "Sets",
        "tab_teams": "Teams",
        "tab_appearance": "Appearance",
        "tab_icons": "Icons",

        "tournament_label": "Tournament name:",
        "format_label": "Series format:",
        "custom_label": "Custom:",
        "show_picks_label": "Show in rotation who picked the killer / who is playing it",

        "banner_no_sets": "⚠ Sets are not configured — fill in killers on the Sets tab",
        "banner_no_teams": "ℹ Teams are not configured (optional)",

        "start_match_button": "Match started",
        "match_started_status": "✓ Match in progress — result entry unlocked",
        "match_not_started_status": "Fill in all sets, then press \"Match started\"",

        "display_override_label": "Widget display:",
        "set_word": "Set:",
        "side_word": "Side:",
        "auto_word": "Auto",

        "live_panel_title": "Current set",
        "no_active_set": "No active set",
        "killer_word": "Killer:",
        "player_word": "Player:",
        "result_group": "Result",
        "full_wipe_label": "4K (full wipe)",
        "stages_label": "Stages (0-11):",
        "fresh_label": "Fresh hooks (0-4):",
        "gens_label": "Generators left (0-5):",
        "entered_label": "Result entered",
        "winner_label": "Set winner:",
        "winner_none": "—",
        "active_side_label": "Currently playing:",

        "score_template": "{a}  {sa} : {sb}  {b}    |    Set {cur}/{bo}",

        "set_n": "Set {n}",
        "picked_by_label": "Picked by:",
        "first_label": "Plays first:",
        "autofill_button": "Auto-assign picks",
        "first_picker_label": "Who picks first:",
        "skip_word": "—",

        "team_label": "Team {x}",
        "name_label": "Name:",
        "color_label": "Color:",
        "roster_label": "Roster (max 12):",
        "add_player_button": "+ Add player",
        "sub_label": "Sub",
        "remove_label": "✕",
        "roster_limit_note": "Roster limit reached — 12 players.",

        "bg_color_label": "Card background color:",
        "bg_opacity_label": "Card opacity:",
        "bg_image_label": "Background image (behind the card):",
        "bg_upload_button": "Upload...",
        "bg_clear_button": "Clear",
        "bg_image_none": "(none)",

        "portrait_group": "Killer portrait & icon",
        "bottom_plate_group": "Bottom plate",
        "portrait_side_label": "Position:",
        "side_left": "Left",
        "side_right": "Right",
        "portrait_gap_label": "Gap to card (px):",

        "icon_style_group": "Killer icons",
        "icon_bg_toggle_label": "Add background under icon",
        "icon_bg_opacity_label": "Icon background opacity:",

        "icons_folder_group": "Icons folder",
        "icons_folder_hint": "For custom icons, specify a folder with PNG files. Files must have matching killer names (e.g. K01_TheTrapper_Portrait.png).",
        "icons_folder_builtin": "Using built-in assets/icons folder",
        "icons_folder_custom": "Custom folder:",
        "icons_folder_browse": "Browse...",
        "icons_folder_reset": "Reset (built-in)",
        "icons_count": "Killers found: {n}",
        "icons_list_title": "Mapped icons:",

        "preset_save": "Save as preset",
        "preset_load": "Load",
        "preset_delete": "Delete",
        "preset_saved": "Preset \"{name}\" saved",
        "preset_name_prompt": "Preset name:",
        "preset_empty_name": "Enter a preset name.",
        "presets_group": "Saved team presets",

        "killer_not_set": "killer not set",
        "bg_group": "Card background",

        "use_color_label": "Use team color",
        "captain_label": "Captain",

        "show_all_killers_label": "Show tournament killer list in rotation",

        "replay_label": "Replay",
        "replay_badge": "[Replay]",
        "match_ended_button": "Match ended",

        "bg_image_opacity_label": "Image opacity:",
        "bg_image_cover_portrait_label": "Extend image over portrait",
        "bg_image_hint": "Recommended size: at least 800x400px (landscape image)",

        "icon_color_label": "Icon background color:",

        "overlay_group": "Killer/player plate (on portrait)",
        "overlay_color_label": "Plate background color:",
        "overlay_opacity_label": "Plate opacity:",
        "overlay_scale_label": "Text scale (%):",

        "wincon_group": "WINCON box",
        "wincon_diamond_use_team_color": "Diamond — team color",
        "wincon_diamond_visible_label": "Show diamond",
        "wincon_diamond_color_label": "Diamond color:",
        "wincon_border_color_label": "Border color:",
        "wincon_border_opacity_label": "Border opacity:",

        "label_case_group": "\"Bo/Set\" label case",
        "label_case_title": "Bo / Set",
        "label_case_lower": "bo / set",
        "label_case_upper": "BO / SET",

        "tab_extra": "Extra",
        "tab_history": "History",
        "tab_winstreak": "Winstreak",
        "tab_attempts": "Attempts",

        "widget_lang_label": "Widget language:",
        "open_browser_btn": "🌐 Open widget",
        "obs_connected": "OBS: connected ({n})",
        "obs_disconnected": "OBS: disconnected",
        "copy_obs_url_btn": "📋 Copy OBS URL",
        "copy_obs_url_copied": "✓ Copied!",
        "overlay_mode_label": "Overlay mode:",
        "overlay_tournament": "Tournament",
        "overlay_winstreak": "Winstreak",
        "overlay_scrims": "Scrims",

        "tab_scrims": "Games",

        "scrims_format_type_label": "Game format:",
        "scrims_killer_scrims": "Killer Scrims",
        "scrims_survivor_scrims": "Survivor Scrims",
        "scrims_pugs_label": "Pugs",
        "scrims_game_format_label": "Game format:",
        "scrims_balance_label": "Balance:",
        "scrims_opponent_label": "Opponent:",
        "scrims_killer_label": "Killer:",
        "scrims_nick_label": "Player nick:",
        "scrims_show_overlay_label": "Show plate under portrait",
        "scrims_widget_lang_label": "Widget language:",

        "scrims_opponent_border_label": "Border around opponent line",
        "scrims_border_color_label": "Border color:",
        "scrims_border_opacity_label": "Border opacity:",
        "scrims_fill_color_label": "Fill color:",
        "scrims_fill_opacity_label": "Fill opacity:",

        "scrims_text_scale_group": "Text scale (Scrims / Pugs)",
        "scrims_ts_format": "Game format:",
        "scrims_ts_balance": "Balance:",
        "scrims_ts_opponent": "Opponent:",

        "rotation_plate_hidden_scrims_label": "Hide bottom plate in Scrims/Pugs",
        "rotation_plate_hidden_ws_label_fixed": "Hide bottom plate in Winstreak",

        "portrait_scale_label": "Killer portrait scale (%):",

        "widget_width_label": "Widget width (px):",
        "rotation_plate_width_label": "Bottom plate width (%):",

        "bg_gradient_group": "Background gradient",
        "bg_gradient_enabled": "Enable gradient",
        "bg_gradient_type_color": "Two colors",
        "bg_gradient_type_transparent": "Color → transparent",
        "bg_gradient_color2_label": "Second color:",
        "bg_gradient_direction_label": "Direction:",
        "bg_gradient_to_bottom": "Top to bottom",
        "bg_gradient_to_top": "Bottom to top",
        "bg_gradient_to_right": "Left to right",
        "bg_gradient_to_left": "Right to left",

        "custom_font_group": "Custom font",
        "custom_font_enabled": "Use custom font",
        "custom_font_load": "Load .ttf/.otf",
        "custom_font_current": "Current: ",
        "custom_font_none": "not loaded",
        "custom_font_clear": "Clear",

        "tab_help": "Help",

        "help_about_title": "About",
        "help_about_text": "DBD Jesus Tools v. 1.1\nAuthors: wydeka, Monroe\n\nStream overlay for Dead by Daylight.",
        "help_modes_title": "Overlay modes",
        "help_modes_text": (
            "Tournament — displays a match between two teams. "
            "Set up teams, sets, and start the match.\n\n"
            "Winstreak — displays a win streak. "
            "Create a streak, add wins, the app stores records.\n\n"
            "Scrims/Pugs — for practice games. "
            "Specify format, balance and opponent."
        ),
        "help_hotkeys_title": "Tips",
        "help_hotkeys_text": (
            "• Browser source in OBS: click '📋 Copy OBS URL' and paste into OBS\n"
            "• Comments can be limited by mode (Tournament / Winstreak / Scrims)\n"
            "• Match history is saved in match_history.json\n"
            "• Winstreaks are saved in winstreak_data.json\n"
            "• Custom killer icons — specify folder in the 'Icons' section"
        ),

        "ws_wr_plate_group": "WR/PB plate style",
        "ws_label_font_group": "WR/PB plate font",
        "ws_lf_label_size": "Label — font size:",
        "ws_lf_label_bold": "Label — bold",
        "ws_lf_label_mono": "Label — monospace",
        "ws_lf_value_size": "Value — font size:",
        "ws_lf_value_bold": "Value — bold",
        "ws_lf_value_mono": "Value — monospace",

        "scrims_vs_label": "vs",

        "ws_create_button": "Create streak",
        "ws_active_label": "Active streak:",
        "ws_no_streaks": "No streaks — create the first one",
        "ws_name_label": "Streak name:",
        "ws_side_label": "Side:",
        "ws_side_killer": "Killer",
        "ws_side_survivor": "Survivor",
        "ws_killer_label": "Killer:",
        "ws_wr_label": "World record:",
        "ws_current_score_label": "Current score:",
        "ws_personal_best_label": "Personal best:",
        "ws_add_win_button": "Add win",
        "ws_reset_button": "Reset score",
        "ws_delete_streak": "Delete streak",
        "ws_dialog_title": "Create streak",
        "ws_delete_confirm": "Delete streak \"{name}\"? All attempts will be lost.",

        "attempts_empty": "No attempts recorded",
        "attempts_delete": "Delete",

        "ws_appearance_wr_group": "WR / Personal Best plate",
        "ws_wr_border_color": "Border color:",
        "ws_wr_border_opacity": "Border opacity:",
        "ws_wr_fill_color": "Fill color:",
        "ws_wr_fill_opacity": "Fill opacity:",
        "ws_text_scale_group": "Text scale (Winstreak)",
        "ws_ts_name": "Streak name:",
        "ws_ts_killer": "Killer + score:",
        "ws_ts_wr": "WR/PB plate:",

        "ws_label_style_group": "WR/PB label style",
        "ws_label_short": "WR / PB",
        "ws_label_full": "World Record / Previous Best",
        "ws_label_lower": "world record / previous best",

        "rotation_plate_hidden_label": "Hide bottom plate (all modes)",
        "rotation_plate_hidden_ws_label": "Hide bottom plate in Winstreak",

        "ws_widget_lang_label": "Widget language:",

        "history_empty": "Match history is empty",
        "history_delete": "Delete",
        "history_export": "Prepare",
        "history_clear_all": "Clear all",
        "history_details_title": "Match details",
        "history_match_time_label": "Match time:",

        "export_window_title": "Match result for publishing",
        "export_copy_button": "Copy all",
        "export_copied": "Copied!",
        "export_settings_group": "Include in result:",
        "export_include_datetime": "Date and time",
        "export_include_tournament": "Tournament name",
        "export_include_score": "Final score",
        "export_include_set_details": "Set details (killer, pick, first)",
        "export_include_results": "Team results (stages/fresh/gens)",
        "export_include_players": "Player names on killer",
        "export_include_winner": "Set winner",
        "export_date_format_label": "Date format:",
        "export_date_numeric": "12.06.2025",
        "export_date_text": "12th June 2025",
        "export_regenerate": "Regenerate",

        "tiebreaker_word": "Tiebreaker",
        "pick_word_export": "Pick",
        "first_word_export": "First",
        "win_marker": "WIN",
        "comments_group": "Comments in bottom plate rotation",
        "comment_modes_label": "Show in modes:",
        "comment_text_label": "Text:",
        "comment_lifetime_label": "Display time (sec):",
        "add_comment_button": "+ Add comment",

        "icons_refresh_button": "Refresh list",

        "text_scale_group": "Text scale",
        "ts_tournament_label": "Tournament name:",
        "ts_format_label": "Bo/Set line:",
        "ts_teams_label": "Teams + score:",
        "ts_wincon_label": "WINCON label:",

        "rotation_height_label": "Bottom plate height (px):",

        "icon_inherit_bg_label": "Use card background under icon",

        "overlay_show_team_label": "Show team name after player nick",
        "overlay_team_custom_label": "Team text (empty = auto):",

        "next_set_button": "Next set",
        "sets_finished_button": "Sets are over",

        "match_ended_hint": "⚠ All sets and results will be cleared",
        "match_ended_confirm": "⚠ Press again to confirm",

        "shadow_group": "Card shadow",
        "shadow_enabled_label": "Enable shadow",
        "shadow_intensity_label": "Shadow intensity:",

        "score_gap_label": "Score gap from team names (px):",
        "score_gap_reset": "Default",

        "wincon_fill_color_label": "WINCON fill color:",
        "wincon_fill_opacity_label": "Fill opacity:",

        "wincon_diamond_team_color_label": "Use team color",
        "wincon_diamond_visible_label": "Show Wincon diamond",
        "wincon_diamond_color_label": "Diamond color:",
        "wincon_border_color_label": "Border color:",
        "wincon_border_opacity_label": "Border opacity:",

        "label_case_label": "Label case:",
        "label_case_title": "Bo / Set",
        "label_case_upper": "BO / SET",
        "label_case_lower": "bo / set",

        "ws_wr_border_color_label": "Border color:",
        "ws_wr_border_opacity_label": "Border opacity:",
        "ws_wr_fill_color_label": "Fill color:",
        "ws_wr_fill_opacity_label": "Fill opacity:",
        "ws_wr_border_color": "WR/PB border color",
        "ws_wr_fill_color": "WR/PB fill color",

        "comment_modes_label": "Show in modes:",
        "appearance_presets_group": "Appearance presets",
        "appearance_preset_select": "Load preset:",
        "appearance_preset_load": "Load",
        "appearance_preset_delete": "Delete",
        "appearance_preset_name": "Preset name:",
        "appearance_preset_save": "Save",
        "appearance_preset_name_empty": "Enter preset name",
        "appearance_preset_confirm_delete": "Delete preset '{name}'?",
        "overlay_align_label": "Text alignment:",
        "overlay_show_team_label": "Show team name",
        "overlay_team_custom_label": "Custom name (optional):",
        "overlay_killer_bottom_label": "Push killer name down when no nickname",
    },
}


def _set_state_getter(fn):
    global _get_state
    _get_state = fn


def T(key, **kwargs):
    state = _get_state() if _get_state else {}
    lang = state.get("app_language", "en")
    text = STRINGS.get(lang, STRINGS["en"]).get(key, STRINGS["en"].get(key, key))
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
