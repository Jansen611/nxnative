# Mario Kart 8 Deluxe (0100152000022000): the rewriter's patches of this game's own code. dm/tools/patch_nso.py loads every profile's patches.py;
# STUBS and CAPABILITIES as described there ("Stubs", "Capabilities").
from nso_asm import ADRP, B, BL

# 4.0.1 (v1507328). The render-layer update (main+0x3cc218) finishes its per-layer animation and view updates, then calls the layout and
# viewport calculators with the manager (x20). Between them each layer's projection object is complete and the frustum has not been built:
# at 0x3cc4e0 the original reloads x0 = x20 for the second call. The stub runs there, changes a 16:9 projection's stored aspect,
# marks the projection dirty (+8) and records the applied aspect in the frame-step state page (+0x204) for the host's presentation.
# The game itself constructs that projection address (`manager + index * 0xc0 + 0x238`, main+0x3cc2b8..0x3cc2c8); the stub bounds the
# index, requires a non-null object, the zero fields at +0xb4/+0xb8 and the stored 16:9 aspect 0x3fe38e39. Any mismatch returns to the
# original instruction. Once widened, the same projection may instead hold the last acknowledged aspect: update it when the drawable
# changes, or restore 16:9 when the request becomes zero. Other aspects are left alone. This does not yet establish scene eligibility.
# Adapted from the method MK8-online's ultrawide PR (#59) reported for this build; the code is ours.
CAMERA_WORDS = (
    ('', 0xB9420209, None),            # ldr w9,[x16,#0x200]      requested aspect, 0 = off
    ('', 0x91083211, None),            # add x17,x16,#0x20c       scene tag bits
    ('', 0x88DFFE31, None),            # ldar w17,[x17]
    ('', 0x12197A31, None),            # bic w17,w17,#0x40        allow the pause bit
    ('', 0x7100223F, None),            # cmp w17,#0x8             require Race and no other known tag
    ('', 0x1A9F0129, None),            # csel w9,w9,wzr,eq        otherwise restore 16:9
    ('', 0xD503201F, None),            # nop                      keep the existing stub layout
    ('', 0xB942060D, None),            # ldr w13,[x16,#0x204]     last acknowledged aspect
    ('', 0x2A0D0131, None),            # orr w17,w9,w13
    ('', None, ('cbz', 17, 'end')),    # nothing requested or previously applied
    ('', 0xB989C28A, None),            # ldrsw x10,[x20,#0x9c0]   the current layer
    ('', 0xF100155F, None),            # cmp x10,#5
    ('', None, ('bhs', 0, 'end')),
    ('', 0x5280180B, None),            # mov w11,#0xc0
    ('', 0x9B0B514C, None),            # madd x12,x10,x11,x20
    ('', 0x9108E18C, None),            # add x12,x12,#0x238       projection record
    ('', 0xF940018E, None),            # ldr x14,[x12]
    ('', None, ('cbzx', 14, 'end')),
    ('', 0xB940B591, None),            # ldr w17,[x12,#0xb4]
    ('', None, ('cbnz', 17, 'end')),
    ('', 0xB940B991, None),            # ldr w17,[x12,#0xb8]
    ('', None, ('cbnz', 17, 'end')),
    ('', 0xB940B191, None),            # ldr w17,[x12,#0xb0]      current aspect bits
    ('', 0x5291C72F, None),            # mov w15,#0x8e39
    ('', 0x72A7FC6F, None),            # movk w15,#0x3fe3,lsl16   16:9 as float bits
    ('', 0x6B0F023F, None),            # cmp w17,w15
    ('', None, ('beq', 0, 'valid')),   # original 16:9
    ('', None, ('cbz', 13, 'end')),    # no prior value owned by the stub
    ('', 0x6B0D023F, None),            # cmp w17,w13
    ('', None, ('bne', 0, 'end')),     # not the last applied value
    ('valid', None, ('cbnz', 9, 'requested')),
    ('', 0x2A0F03EE, None),            # mov w14,w15              zero request restores 16:9
    ('', None, ('b', 0, 'apply')),
    ('requested', 0x2A0903EE, None),   # mov w14,w9
    ('apply', 0x6B0E023F, None),       # cmp w17,w14
    ('', None, ('beq', 0, 'ack')),
    ('', 0xB900B18E, None),            # str w14,[x12,#0xb0]
    ('', 0x5280002F, None),            # mov w15,#1
    ('', 0x3900218F, None),            # strb w15,[x12,#8]        mark the projection changed
    ('ack', 0x91081210, None),         # add x16,x16,#0x204
    ('', 0x889FFE09, None),            # stlr w9,[x16]            acknowledge after the projection write
    ('end', 0xAA1403E0, None),         # mov x0,x20               the original instruction
    ('', 0xD65F03C0, None),            # ret
)


# Install the camera-aspect stub at the 4.0.1 site and return there.
def CameraAspect(ctx):
    site = 0x3CC4E0
    ctx.site(site, 'e00314aa')
    start = ctx.here()
    labels = {label: start + 4 * (1 + index) for index, (label, _, _) in enumerate(CAMERA_WORDS) if label}
    words = []
    for index, (_, word, branch) in enumerate(CAMERA_WORDS):
        if word is not None:
            words.append(word)
            continue
        pc = start + 4 * (1 + index)
        kind, register, target = branch
        delta = labels[target] - pc
        assert delta % 4 == 0
        if kind == 'b':
            words.append(B(pc, labels[target]))
            continue
        assert -(1 << 20) <= delta < (1 << 20)
        imm = (delta // 4) & 0x7FFFF
        if kind == 'cbz':
            word = 0x34000000 | (imm << 5) | register
        elif kind == 'cbzx':
            word = 0xB4000000 | (imm << 5) | register
        elif kind == 'cbnz':
            word = 0x35000000 | (imm << 5) | register
        elif kind == 'bhs':
            word = 0x54000002 | (imm << 5)
        elif kind == 'bne':
            word = 0x54000001 | (imm << 5)
        elif kind == 'beq':
            word = 0x54000000 | (imm << 5)
        else:
            raise ValueError(f'unknown camera branch {kind}')
        words.append(word)
    ctx.emit(ADRP(16, start, ctx.state))
    for word in words:
        ctx.emit(word)
    ctx.put(site, [B(site, start) | 0x80000000],
            'experimental widescreen: a 16:9 projection takes or restores the host aspect (state +0x200) and acknowledges it (+0x204)')

# Scene tags: the UI manager's copied object list, sampled where main+0x8bd7f8 resumes it, one bit per object ID:
# 33/44/47/105/117/58/111/112, 102-104 and the menu IDs 32/35/37/53. The words are those the isolated diagnostic ran with.
SCENE_TAG_SITE = 0x8BD7F8
SCENE_TAG_ORIGINAL = 'e80b80b9'          # ldrsw x8,[sp,#8], re-executed at the stub's end
SCENE_HEAD = (0xB9400BE9, 0x7100813F, 0x540004E8, 0xF9400BEA, 0xB40004AA,
              0x5280000B, 0x34000489, 0xF840854C, 0xB40003EC, 0xB940E98D)
SCENE_CHAIN = (0x54000041, 0x3200016B, 0x7100B1BF, 0x54000041, 0x321F016B, 0x7100BDBF, 0x54000041, 0x321E016B,
               0x7101A5BF, 0x54000041, 0x321D016B, 0x7101D5BF, 0x54000041, 0x321C016B, 0x7100E9BF, 0x54000041,
               0x321B016B, 0x7101BDBF, 0x54000041, 0x321A016B, 0x7101C1BF, 0x54000041, 0x3219016B, 0x710199BF,
               0x54000083, 0x7101A1BF, 0x54000048, 0x3218016B, 0x51000529, 0x17FFFFDE)
SCENE_FINISH = (0x5280000B, None, 0x91083210, 0x889FFE0B, 0xB9800BE8, 0xD65F03C0)   # None: adrp to the state page
SCENE_MENU = (0x710081BF, 0x54000041, 0x3217016B, 0x71008DBF, 0x54000041, 0x3216016B, 0x710095BF,
              0x54000041, 0x3215016B, 0x7100D5BF, 0x54000041, 0x3214016B, 0x710085BF, 0x14000000)


# Sample the game's copied UI list into the state page, then run the displaced instruction and return.
def SceneTags(ctx):
    ctx.site(SCENE_TAG_SITE, SCENE_TAG_ORIGINAL)
    start = ctx.here()
    words = list(SCENE_HEAD)
    cross_at = len(words)
    words.append(0)
    chain_at = len(words)
    words.extend(SCENE_CHAIN)
    for word in SCENE_FINISH:
        words.append(ADRP(16, start + 4 * len(words), ctx.state) if word is None else word)
    menu_at = len(words)
    words.extend(SCENE_MENU)
    words[cross_at] = B(start + 4 * cross_at, start + 4 * menu_at)
    words[-1] = B(start + 4 * (len(words) - 1), start + 4 * chain_at)
    for word in words:
        ctx.emit(word)
    ctx.put(SCENE_TAG_SITE, [BL(SCENE_TAG_SITE, start)],
            "experimental widescreen: the UI manager's object list is sampled into the state page (+0x20c)")


# Both stubs of this build: the camera aspect and the scene tags it is gated on.
def WidescreenStubs(ctx):
    CameraAspect(ctx)
    SceneTags(ctx)


STUBS = {'158c0c7399aabd7bf83795c2ef3484c7': WidescreenStubs}
CAPABILITIES = {'158c0c7399aabd7bf83795c2ef3484c7': ('CAMERA_ASPECT', 'SCENE_TAGS')}

BINDING = [
    {'what': 'Mario Kart 8 Deluxe 4.0.1 camera aspect (experimental)', 'now': 'build', 'goal': 'unreviewed', 'purpose': 'rendering',
     'why': "the render-layer update, its projection records and the projection vtable were read in this build's rewritten main; the stored aspect is the field the game's own projection calculator writes. No function-matched form yet, and the layer, viewport and scene eligibility rules that MK8-online reported are not ported, so the stub relies on the projection structure alone"},
]
