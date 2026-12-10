## Bear cheat: money 999999 + max 5 skills (massage, repair, lockpick,
## discount/haggling, stealth). Applied on game start and after every
## save load, and kept topped up periodically.

init python:
    def _bear_cheat():
        try:
            store.g_gold = 999999
        except Exception:
            pass
        try:
            for _s in (getattr(store, "g_InventorySkill", None) or []):
                if getattr(_s, "pKey", None) in ("massage", "repair", "lockpick", "discount", "stealth"):
                    _s.level = 10
                    _s.exp = 9999
        except Exception:
            pass

    config.after_load_callbacks.append(_bear_cheat)
    if hasattr(config, "start_callbacks"):
        config.start_callbacks.append(_bear_cheat)
    if hasattr(config, "periodic_callbacks"):
        config.periodic_callbacks.append(_bear_cheat)
