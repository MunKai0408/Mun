## Replay Gallery screen ######################################
##
## This is a simple screen that shows buttons that replay a scene from the game.
init python:

    maxthumbx = config.screen_width / (3 + 1)
    maxthumby = config.screen_height / (3 + 1)

    replay_page = 0

    class ReplayItem:
        def __init__(self, thumbs, replay, name, locked="locked"):
            self.thumbs = thumbs
            self.replay = replay
            self.name = name
            self.locked=locked

    #add replay items here format below
    #Replay_items.append(ReplayItem(["the thumbnail"], "the_label_from_code", "brief description"))
    Replay_items = []

    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_masturbate1_scene", "Ayumi masturbate"))
    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_handjob1_scene", "Ayumi handjob"))
    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_boobjob1_scene", "Ayumi boobjob"))
    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_finger1_scene", "Ayumi fingering"))
    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_finger1_scene", "Ayumi fingering"))
    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_blowjob_scene", "Ayumi blowjob"))
    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_blowjob_scene", "Ayumi blowjob"))
    Replay_items.append(ReplayItem("ayumi_replay", "ayumi_missionary_scene", "Ayumi missionary"))

    Replay_items.append(ReplayItem("emi_replay", "emi_masturbate1_scene", "Emi masturbate"))
    Replay_items.append(ReplayItem("emi_replay", "emi_kiss_hotel_scene", "Emi kiss"))
    Replay_items.append(ReplayItem("emi_replay", "emi_doggy_armpull_scene", "Emi doggy while pulling arms"))
    Replay_items.append(ReplayItem("emi_replay", "emi_pronebone_hotel_scene", "Emi pronebone"))
    Replay_items.append(ReplayItem("emi_replay", "emi_kiss_hotel_alt_scene", "Emi kiss ALT"))
    Replay_items.append(ReplayItem("emi_replay", "emi_doggy_armpull_alt_scene", "Emi doggy while pulling arms ALT"))
    Replay_items.append(ReplayItem("emi_replay", "emi_pronebone_hotel_alt_scene", "Emi pronebone ALT"))
    

    Replay_items.append(ReplayItem("riko_replay", "riko_foreplay_store_scene", "Riko foreplay"))
    Replay_items.append(ReplayItem("riko_replay", "riko_blowjob_store_scene", "Riko blowjob"))
    Replay_items.append(ReplayItem("riko_replay", "riko_blowjob_store_alt_scene", "Riko blowjob Alt"))
    Replay_items.append(ReplayItem("riko_replay", "riko_fullnelson_store_scene", "Riko fullnelson"))
    Replay_items.append(ReplayItem("riko_replay", "riko_standingdoggy_bathroom_step1_scene", "Riko standing doggy p1"))
    Replay_items.append(ReplayItem("riko_replay", "riko_standingdoggy_bathroom_step2_scene", "Riko standing doggy p2"))
    Replay_items.append(ReplayItem("riko_replay", "riko_locker_scene", "Riko school locker"))

    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_boobgrope1_scene", "Katsumi boobs groping"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_boobjob_alley_scene", "Katsumi boobjob"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_boobjob_alley_alt_scene", "Katsumi boobjob ALT"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_buttplug_scene", "Katsumi buttplug pulling"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_analdoggy_office_scene", "Katsumi anal doggystyle"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_blowjob_scene", "Katsumi double masked blowjob"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_blowjob_alt_scene", "Katsumi double masked blowjob alt"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_tugofwar_scene", "Katsumi tug-of-war"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_standing_scene", "Katsumi dancer"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_standing_futa_scene", "Katsumi x Rei futa dancer"))
    Replay_items.append(ReplayItem("katsumi_replay", "katsumi_standing_alt_scene", "Katsumi dancer alt"))

    Replay_items.append(ReplayItem("rei_replay", "rei_booksorting_scene", "Rei sorting books"))
    Replay_items.append(ReplayItem("rei_replay", "rei_footjob_step1_scene", "Rei footjob p1"))
    Replay_items.append(ReplayItem("rei_replay", "rei_footjob_step2_scene", "Rei footjob p2"))
    Replay_items.append(ReplayItem("rei_replay", "rei_reverse_cowgirl_step1_scene", "Rei x Futa Katsumi reverse cowgirl p1"))
    Replay_items.append(ReplayItem("rei_replay", "rei_reverse_cowgirl_step2_scene", "Rei x Futa Katsumi reverse cowgirl p2"))
    Replay_items.append(ReplayItem("rei_replay", "rei_reverse_cowgirl_step1_alt_scene", "Rei reverse cowgirl p1"))
    Replay_items.append(ReplayItem("rei_replay", "rei_reverse_cowgirl_step2_alt_scene", "Rei reverse cowgirl p2"))

    Replay_items.append(ReplayItem("riley_replay", "riley_punchbag_scene", "Riley punching"))
    Replay_items.append(ReplayItem("riley_replay", "riley_squat_scene", "Riley squatting"))
    Replay_items.append(ReplayItem("riley_replay", "riley_warmup_scene", "Riley warming up"))
    Replay_items.append(ReplayItem("riley_replay", "riley_blowjob_scene", "Riley blowjob"))
    Replay_items.append(ReplayItem("riley_replay", "riley_special_dance_scene", "Riley 2026 dance"))

    Replay_items.append(ReplayItem("akane_replay", "akane_buttslap_scene", "Akane butt slapping"))
    Replay_items.append(ReplayItem("akane_replay", "akane_buttwiggle_scene", "Akane butt wiggling"))
    Replay_items.append(ReplayItem("akane_replay", "akane_buttjob_scene", "Akane buttjob"))
    Replay_items.append(ReplayItem("akane_replay", "akane_doggy_step1_scene", "Akane doggy p1"))
    Replay_items.append(ReplayItem("akane_replay", "akane_doggy_step2_scene", "Akane doggy p2"))

    Replay_items.append(ReplayItem("mika_replay", "mika_groping_classroom_scene", "Mika groping"))
    Replay_items.append(ReplayItem("mika_replay", "mika_lewddance_classroom_scene", "Mika dance"))
    Replay_items.append(ReplayItem("mika_replay", "mika_dickslap_classroom_scene", "Mika slapped with dick"))
    Replay_items.append(ReplayItem("mika_replay", "mika_cowgirl_classroom_step1_scene", "Mika cowgirl p1"))
    Replay_items.append(ReplayItem("mika_replay", "mika_cowgirl_classroom_step2_scene", "Mika cowgirl p2"))

    Replay_items.append(ReplayItem("saeko_replay", "saeko_butterfly_insertion_scene", "Saeko orgy p1"))
    Replay_items.append(ReplayItem("saeko_replay", "saeko_butterfly_scene", "Saeko orgy p2"))
    Replay_items.append(ReplayItem("saeko_replay", "saeko_pronebone_scene", "Saeko orgy p3"))
    Replay_items.append(ReplayItem("saeko_replay", "saeko_forcedblowjob_scene", "Saeko orgy p4"))
    Replay_items.append(ReplayItem("saeko_replay", "saeko_orgy_scene", "Saeko orgy p5"))
    Replay_items.append(ReplayItem("saeko_replay", "saeko_doggy_scene", "Saeko orgy p6"))
    Replay_items.append(ReplayItem("saeko_replay", "saeko_orgy_final_scene", "Saeko orgy p7"))

    Replay_items.append(ReplayItem("elena_replay", "elena_cunnilingus_scene", "Elena cunnilingus"))
    Replay_items.append(ReplayItem("elena_replay", "elena_boobsucking_scene", "Elena cuddle"))
    Replay_items.append(ReplayItem("elena_replay", "elena_piledriver_scene", "Elena piledriver"))

    Replay_items.append(ReplayItem("tomoka_replay", "tomoka_doggy_scene", "Tomoka doggy"))
    Replay_items.append(ReplayItem("tomoka_replay", "tomoka_cowgirl_step1_scene", "Tomoka cowgirl p1"))
    Replay_items.append(ReplayItem("tomoka_replay", "tomoka_cowgirl_step2_scene", "Tomoka cowgirl p2"))
    Replay_items.append(ReplayItem("tomoka_replay", "tomoka_reversecowgirl_scene", "Tomoka reversecowgirl"))
    Replay_items.append(ReplayItem("tomoka_replay", "tomoka_reversecowgirl_alt_scene", "Tomoka reversecowgirl alt"))
    Replay_items.append(ReplayItem("tomoka_replay", "tomoka_doggy_gym_scene", "Tomoka doggy"))

    Replay_items.append(ReplayItem("unknown_replay", "prologue_step1_scene", "Prologue fuck p1"))
    Replay_items.append(ReplayItem("unknown_replay", "prologue_step2_scene", "Prologue fuck p2"))
    Replay_items.append(ReplayItem("unknown_replay", "prologue_step2_alt_scene", "Prologue fuck p2 Alt"))

    Replay_items.append(ReplayItem("unknown_replay", "futa_katsumi_ayumi_oyster_scene", "Futa Katsumi x Ayumi"))
    Replay_items.append(ReplayItem("unknown_replay", "futa_katsumi_ayumi_3some_scene", "Futa Katsumi x Ayumi x MC"))
    Replay_items.append(ReplayItem("unknown_replay", "ayumi_katsumi_3some_scene", "Katsumi x Ayumi x MC"))

    Replay_items.append(ReplayItem("unknown_replay", "traingirl_boobsucking_scene", "Girl at train station."))

    Replay_items.append(ReplayItem("unknown_replay", "reina_anal_scene", "Reina anal scene."))

    Replay_items.append(ReplayItem("unknown_replay", "lesbians_eating_scene", "Lesbian licking pussy"))
    Replay_items.append(ReplayItem("unknown_replay", "lesbians_69_scene", "Lesbians 69"))

    Replay_items.append(ReplayItem("unknown_replay", "fight1_ken_scene", "Ken fighting 1"))
    Replay_items.append(ReplayItem("unknown_replay", "fight1_hiroshi_scene", "Hiroshi fighting 1"))



# a black background screen for the selection
image black = "#000000"

#replay thumbnails images setup defined here

image unknown_replay = ("images/pinup/pinup_unknown.webp")
image ayumi_replay = ("images/pinup/pinup_ayumi_standard.webp")
image emi_replay = ("images/pinup/pinup_emi_standard.webp")
image riley_replay = ("images/pinup/pinup_riley_standard.webp")
image rei_replay = ("images/pinup/pinup_rei_standard.webp")
image riko_replay = ("images/pinup/pinup_riko_standard.webp")
image akane_replay = ("images/pinup/pinup_akane_standard.webp")
image katsumi_replay = ("images/pinup/pinup_katsumi_standard.webp")
image mika_replay = ("images/pinup/pinup_mika_standard.webp")
image tomoka_replay = ("images/pinup/pinup_tomoka_standard.webp")
image elena_replay = ("images/pinup/pinup_elena_standard.webp")
image saeko_replay = ("images/pinup/pinup_saeko_standard.webp")
