# Mario Kart 8 Deluxe (0100152000022000): the rewriter's patches of this game's own code. dm/tools/patch_nso.py loads every profile's patches.py;
# STUBS and CAPABILITIES as described there ("Stubs", "Capabilities").
from nso_asm import ADRP, B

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

STUBS = {'158c0c7399aabd7bf83795c2ef3484c7': CameraAspect}
CAPABILITIES = {'158c0c7399aabd7bf83795c2ef3484c7': ('CAMERA_ASPECT',)}

BINDING = [
    {'what': 'Mario Kart 8 Deluxe 4.0.1 camera aspect (experimental)', 'now': 'build', 'goal': 'unreviewed', 'purpose': 'rendering',
     'why': "the render-layer update, its projection records and the projection vtable were read in this build's rewritten main; the stored aspect is the field the game's own projection calculator writes. No function-matched form yet, and the layer, viewport and scene eligibility rules that MK8-online reported are not ported, so the stub relies on the projection structure alone"},
]
