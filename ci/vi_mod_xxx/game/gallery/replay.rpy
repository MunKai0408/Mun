## Replay Gallery screen ######################################
## Take care when making changes to this file #################

screen Replayexit():
    zorder 100
    imagebutton:
        auto "images/replay/exit_%s.png" 
        action EndReplay() 
        yalign .99 
        xalign .99
            #yes AUTO create 2 images titled exit_hover.png and exit_idle.png
            #if you want to change the images for this screen

#add these 2 line below if you want an exit button during the replay(optional)
#this must be added after every label used for replay
# label replayOne
#     if _in_replay:
#         show screen Replayexit

screen replay_gallery_A():
    tag menu
    add "black"

    $start = replay_page * 9
    $end = min(start + 9 - 1, len(Replay_items) - 1)

    #grid for images
    grid 3 3:
        xfill True
        yfill True

        for i in range(start, end + 1):
            if renpy.seen_label(Replay_items[i].replay):
                imagebutton:
                    idle Replay_items[i].thumbs
                    style "gallery_button" #delete this line to remove hover
                    action Replay(Replay_items[i].replay)
                    xalign 0.5
                    yalign 0.5
                    at imageThumb
            else:
                vbox xalign 0.5 yalign 0.5:
                    image Replay_items[i].locked:
                        at imageThumb
        #required to fill in empty grid items (do not change)
        for i in range(end - start + 1, 9):
            null

    #grid for info
    grid 3 3:
        pos (gx2, gy2)
        xfill True
        yfill True
        for i in range(start, end + 1):
            if renpy.seen_label(Replay_items[i].replay):
                hbox:
                    style_prefix "name"
                    spacing maxthumbx - 20
                    text Replay_items[i].name
                    xysize(sx, sy)
            else:
                null
        #required to fill in empty grid items (do not change)
        for i in range(end - start + 1, 9):
            null

    #previous/next buttons
    if replay_page > 0:
        textbutton "{color=#fff}Trước{/color}":
            action SetVariable("replay_page", replay_page - 1)
            xalign 0.1
            yalign 0.98
            background "#000"
    if (replay_page + 1) * 9 < len(Replay_items):
        textbutton "{color=#fff}Tiếp{/color}":
            action SetVariable("replay_page", replay_page + 1)
            xalign 0.9
            yalign 0.98
            background "#000"
    #return button
    textbutton "{color=#fff}Quay lại{/color}":
        action Return()
        xalign 0.5
        yalign 0.98
        background "#000"

screen replay_gallery_B():

    tag menu
    use game_menu(_("{size=-20}Replay Gallery{/size}"), scroll="viewport"):
        style_prefix "about"

    $start = replay_page * 9
    $end = min(start + 9 - 1, len(Replay_items) - 1)

    #grid for images
    grid maxnumx maxnumy:
        pos (gx1, gy1)
        yfill True
        xspacing 25
        yspacing - 160

        for i in range(start, end + 1):
            if renpy.seen_label(Replay_items[i].replay):
                imagebutton:
                    idle Replay_items[i].thumbs
                    style "gallery_button" #delete this line to remove hover
                    action Replay(Replay_items[i].replay)
                    xalign 0.5
                    yalign 0.5
                    at imageThumb
            else:
                vbox xalign 0.5 yalign 0.5:
                    image Replay_items[i].locked:
                        at imageThumb

        #required to fill in empty grid items (do not change)
        for i in range(end - start + 1, 9):
            null

    #grid for info
    grid maxnumx maxnumy:
        pos (gx2, gy2)
        yfill True
        xspacing 25
        yspacing -160
        
        for i in range(start, end + 1):
            if renpy.seen_label(Replay_items[i].replay):
                hbox:
                    style_prefix "name"
                    xalign 0.0
                    yalign 0.1
                    text Replay_items[i].name
                    xysize(sx, sy)
            else:
                null

        #required to fill in empty grid items (do not change)
        for i in range(end - start + 1, 9):
            null

    #previous/next buttons
    if replay_page > 0:
        textbutton "{color=#fff}Trước{/color}":
            action SetVariable("replay_page", replay_page - 1)
            xalign 0.1
            yalign 0.98
            background "#000"
    if (replay_page + 1) * 9 < len(Replay_items):
        textbutton "{color=#fff}Tiếp{/color}":
            action SetVariable("replay_page", replay_page + 1)
            xalign 0.9
            yalign 0.98
            background "#000"

