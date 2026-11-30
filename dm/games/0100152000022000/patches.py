# Mario Kart 8 Deluxe (0100152000022000): the rewriter's patches of this game's own code. dm/tools/patch_nso.py loads every profile's patches.py;
# STUBS and CAPABILITIES as described there ("Stubs", "Capabilities").
from nso_asm import ADRP, B

# 4.0.1 (v1507328). The render-layer update (main+0x3cc218) finishes its per-layer animation and view updates, then calls the layout and
# viewport calculators with the manager (x20). Between them each layer's projection object is complete and the frustum has not been built:
# at 0x3cc4e0 the original reloads x0 = x20 for the second call. The stub runs there, changes only a 16:9 projection's stored aspect,
# marks the projection dirty (+8) and records the applied aspect in the frame-step state page (+0x204) for the host's presentation.
# The game itself constructs that projection address (`manager + index * 0xc0 + 0x238`, main+0x3cc2b8..0x3cc2c8); the stub bounds the
# index, requires a non-null object, the zero fields at +0xb4/+0xb8 and the stored 16:9 aspect 0x3fe38e39. Any mismatch returns to the
# original instruction. Adapted from the method MK8-online's ultrawide PR (#59) reported for this build; the code is ours.
_cameraWords = (
    (0xB9420209, None),          # ldr w9,[x16,#0x200]      the host's requested aspect, 0 = off
    (None, ('cbz', 9)),          # cbz w9,end
    (0x1E270120, None),          # fmov s0,w9
    (0xB989C28A, None),          # ldrsw x10,[x20,#0x9c0]   the current layer
    (0xF100155F, None),          # cmp x10,#5
    (None, ('bhs', None)),       # b.hs end
    (0x5280180B, None),          # mov w11,#0xc0
    (0x9B0B514C, None),          # madd x12,x10,x11,x20
    (0x9108E18C, None),          # add x12,x12,#0x238       the layer's projection record
    (0xF940018E, None),          # ldr x14,[x12]
    (None, ('cbzx', 14)),        # cbz x14,end              no projection object
    (0xB940B591, None),          # ldr w17,[x12,#0xb4]
    (None, ('cbnz', 17)),        # cbnz w17,end
    (0xB940B991, None),          # ldr w17,[x12,#0xb8]
    (None, ('cbnz', 17)),        # cbnz w17,end
    (0xBD40B181, None),          # ldr s1,[x12,#0xb0]       the stored aspect
    (0x1E260031, None),          # fmov w17,s1
    (0x5291C72F, None),          # mov w15,#0x8e39
    (0x72A7FC6F, None),          # movk w15,#0x3fe3,lsl16   16:9 as float bits
    (0x6B0F023F, None),          # cmp w17,w15
    (None, ('bne', None)),       # b.ne end                 already widened, or not 16:9
    (0xBD00B180, None),          # str s0,[x12,#0xb0]
    (0x5280002F, None),          # mov w15,#1
    (0x3900218F, None),          # strb w15,[x12,#8]        mark the projection changed
    (0x91081210, None),          # add x16,x16,#0x204
    (0xB9000209, None),          # str w9,[x16]             acknowledge the applied aspect (+0x204)
    (0xAA1403E0, None),          # mov x0,x20               the original instruction
    (0xD65F03C0, None),          # ret
)


# Install the camera-aspect stub at the 4.0.1 site and return there.
def camera_aspect(ctx):
    site = 0x3CC4E0
    ctx.site(site, 'e00314aa')
    start = ctx.here()
    words_length = 1 + len(_cameraWords)
    end = start + 4 * (words_length - 2)   # the mov x0,x20: every guard returns there, and the normal path falls into it
    words = []
    for index, (word, branch) in enumerate(_cameraWords):
        if word is not None:
            words.append(word)
            continue
        pc = start + 4 * (1 + index)
        imm = ((end - pc) // 4) & 0x7FFFF
        kind, register = branch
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
        words.append(word)
    ctx.emit(ADRP(16, start, ctx.state))
    for word in words:
        ctx.emit(word)
    ctx.put(site, [B(site, start) | 0x80000000],
            'experimental widescreen: a 16:9 projection takes the host aspect (state +0x200) and acknowledges it (+0x204)')

STUBS = {'158c0c7399aabd7bf83795c2ef3484c7': camera_aspect}
CAPABILITIES = {'158c0c7399aabd7bf83795c2ef3484c7': ('CAMERA_ASPECT',)}

BINDING = [
    {'what': 'Mario Kart 8 Deluxe 4.0.1 camera aspect (experimental)', 'now': 'build', 'goal': 'unreviewed', 'purpose': 'rendering',
     'why': "the render-layer update, its projection records and the projection vtable were read in this build's rewritten main; the stored aspect is the field the game's own projection calculator writes. No function-matched form yet, and the layer, viewport and scene eligibility rules that MK8-online reported are not ported, so the stub relies on the projection structure alone"},
]
