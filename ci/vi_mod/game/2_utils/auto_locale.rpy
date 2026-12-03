init -1 python:
    import re

    # PATCHED for iOS (Viet Hoa Boi Bear): the stock line was
    #     os_lang = get_os_language().lower()
    # On iPhone, get_os_language() takes the macOS branch and dies with
    # PermissionError (subprocess is forbidden on iOS), crashing the game
    # at startup. Fall back to an empty locale — detect_lang() then simply
    # finds no match, exactly as on a PC with an unsupported locale.
    try:
        os_lang = get_os_language().lower()
    except Exception:
        os_lang = ""

    def detect_lang():
        if len(build_type)>1 and persistent.auto_detect_lang==True:
            for item in build_type:
                target_lang=item.lang_code if item.lang_code else item.language
                print(f'{target_lang} vs {os_lang}')
                if re.search(re.compile(target_lang), os_lang):
                    print(f'Locale detected as {item.language}')
                    print(f'Setting language to {item.language}...')

                    toggle_language(item)
                    persistent.virgin=True
                    return True

            print(f'{os_lang} was not detected.')
            return False
        else:
            print(f'Language defaulted.')
            return False
# Decompiled by unrpyc: https://github.com/CensoredUsername/unrpyc
