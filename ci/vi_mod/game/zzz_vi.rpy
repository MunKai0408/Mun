# Vietnamese language pack for Countryside Cumsluts — Viet Hoa Boi Bear.
# Registers 'vi' in the game's own multi-language system (build_type /
# build_type_all), and pre-selects it on a fresh install so the game starts
# in Vietnamese. All other languages remain selectable in-game.

init 1000 python:
    try:
        _vi_lan = lang_object(
            language='vi',
            select_title="Tiếng Việt",
            splash_message="Hãy chọn ngôn ngữ của bạn.\nViệt Hoá Bởi Bear",
            player_name=persistent.default_player_name,
        )
        if _vi_lan.language not in [i.language for i in build_type_all]:
            build_type_all = build_type_all + (_vi_lan,)
        if _vi_lan.language not in [i.language for i in build_type]:
            build_type = build_type + (_vi_lan,)

        if persistent.language is None:
            persistent.language = 'vi'
            process_lang_list('vi')
            # Mirror the first-run defaults the splashscreen label would set,
            # so skipping the language picker changes nothing else.
            if persistent.hentai_audio_exists:
                persistent.newsound = "ha"
            else:
                persistent.newsound = "nm"
            persistent.virgin = True
    except Exception:
        pass


init 1001 python:
    # On the very first interaction of a fresh install, hand the language
    # over through the game's own toggle_language() so Ren'Py's preference
    # language (used by UI string lookups) is set to Vietnamese too, exactly
    # as if the player had tapped "Tiếng Việt" on the language picker.
    def _vi_autofix():
        try:
            if getattr(persistent, "_vi_autofix_done", False):
                return
            if persistent.language == 'vi' and _preferences.language != 'vi':
                persistent._vi_autofix_done = True
                toggle_language(find_lang_object('vi'))
        except Exception:
            pass

    config.interact_callbacks.append(_vi_autofix)
