## Vietnamese localization bootstrap (Bear)
## Fresh installs start in Vietnamese; the language can be changed back
## in Preferences (a "Tiếng Việt" button is added there by the mod).

define config.default_language = "vietnamese"

translate vietnamese python:
    gui.about = "Việt Hoá Bởi Bear"

## v4 fix 1: bold text. The HarfBuzz shaper gives Ren'Py's synthetic bold
## zero extra advance, so bold glyphs overprint each other ("Chìa khoá"
## collision). The core (FreeType) shaper adds the faux-bold advance.
## say_thought inherits from say_dialogue, so it is covered too.
style say_dialogue:
    shaper "coreshaper"

## v4 fix 2: dialogue position on the small (phone) variant. The stock
## small variant puts dialogue at x=135 / name at x=120, but the visible
## phone textbox frame only starts at x=288, so text spilled left of the
## frame. Move text inside the frame (frame spans ~288..1632 of 1920):
## dialogue x 330 with width 1260 (right edge 1590), name x 300.
## Variant-scoped style properties: desktop values are untouched.
style say_dialogue:
    variant "small"
    xpos 330
    xsize 1260

style namebox:
    variant "small"
    xpos 300

init python:
    if renpy.variant("small"):
        gui.dialogue_xpos = 330
        gui.dialogue_width = 1260
        gui.name_xpos = 300
