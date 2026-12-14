# Part 02 - re-enable the hit-and-break roadside object system.
# The race overlay initialises its master enable flag (RAM 0x8006793c) to 0 and nothing ever sets it;
# this rewrites the initialiser at RAM 0x80040c60 (ROM 0x597f0) to store 1 instead.
import struct
ROM_OFF = 0x597f0
OLD = [0x3c018006, 0xac20793c, 0x3c018006, 0xac2e7954, 0x3c018006, 0x240fffff, 0xac2f794c, 0x03e00008]
NEW = [0x3c018006,            # lui   $at, 0x8006
       0x240f0001,            # addiu $t7, $zero, 1
       0xac2f793c,            # sw    $t7, 0x793c($at)   <- enable flag = 1
       0xac2e7954,            # sw    $t6, 0x7954($at)
       0x240fffff,            # addiu $t7, $zero, -1
       0xac2f794c,            # sw    $t7, 0x794c($at)
       0x03e00008,            # jr    $ra
       0xac207938]            # sw    $zero, 0x7938($at)  (delay slot: no animal active yet)
EXPERIMENTAL = False
# The loader at RAM 0x80041a60 walks lists of {asset id, ref.ptr, ref.flag, ref.handle} and hands ref.ptr to the
# model builder (0x8011d5d4), but nothing in the shipped game ever turns the id into a pointer, so it built a model
# from address 0 and crashed. Rewritten to fetch each asset with the resident loader (0x80000480, returns a physical
# address) first.
LOADER_OFF = 0x5a5f0
LOADER_OLD0 = [0x27bdffe0, 0xafb10018, 0xafb00014]
LOADER = [0x27bdffe0,   # addiu $sp, $sp, -0x20
          0xafbf001c,   # sw    $ra, 0x1c($sp)
          0xafb00014,   # sw    $s0, 0x14($sp)
          0x10000009,   # b     check
          0x00808025,   #  move $s0, $a0
          0x0c000120,   # L: jal 0x80000480        asset_load(id)
          0xae000008,   #  sw   $zero, 8($s0)
          0x3c018000,   # lui   $at, 0x8000
          0x00412021,   # addu  $a0, $v0, $at
          0x0c047575,   # jal   0x8011d5d4         build model
          0xae040004,   #  sw   $a0, 4($s0)
          0xae02000c,   # sw    $v0, 0xc($s0)
          0x26100010,   # addiu $s0, $s0, 0x10
          0x8e040000,   # check: lw $a0, 0($s0)
          0x2401ffff,   # addiu $at, $zero, -1
          0x1481fff5,   # bne   $a0, $at, L
          0x00000000,   #  nop
          0x8fbf001c,   # lw    $ra, 0x1c($sp)
          0x8fb00014,   # lw    $s0, 0x14($sp)
          0x03e00008,   # jr    $ra
          0x27bd0020]   #  addiu $sp, $sp, 0x20
# Track gate. In the arcade game the cows and deer are only loaded on Iowa (track 9) and Indiana (track 11), so the
# model loader at RAM 0x80040c8c is rewritten: it turns the system on for those two tracks only (and loads nothing
# anywhere else, leaving every other race as shipped). It always loads the cow list; the shipped code picked a
# hay-bale list on Iowa that the spawner never uses.
GATE_OFF = 0x80040c8c - 0x7ffe7470
TRACKS = (1 << 9) | (1 << 11)
GATE_OLD0 = [0x3c0e8006, 0x8dce793c, 0x3c0f8015]
GATE = [0x3c0f8015,            # lui   $t7, 0x8015
        0x8def0a80,            # lw    $t7, 0xa80($t7)      current track
        0x340e0000 | TRACKS,   # ori   $t6, $zero, track mask
        0x01ee7006,            # srlv  $t6, $t6, $t7
        0x31ce0001,            # andi  $t6, $t6, 1
        0x3c018006,            # lui   $at, 0x8006
        0x11c0000b,            # beqz  $t6, done
        0xac2e793c,            #  sw   $t6, 0x793c($at)     enable flag = on an animal track?
        0x3c048004,            # lui   $a0, 0x8004
        0x0c010698,            # jal   0x80041a60           animal models
        0x248453cc,            #  addiu $a0, $a0, 0x53cc
        0x3c048004,            # lui   $a0, 0x8004
        0x0c010698,            # jal   0x80041a60           debris models
        0x248453ec,            #  addiu $a0, $a0, 0x53ec
        0, 0, 0, 0]            # (done: falls into the function's epilogue at 0x80040cd4)
def apply(rom, r):
    assert list(struct.unpack_from('>3I', rom, GATE_OFF)) == GATE_OLD0, 'unexpected code at the model loader'
    assert len(GATE) == 18; struct.pack_into('>18I', rom, GATE_OFF, *GATE)
    assert list(struct.unpack_from('>3I', rom, LOADER_OFF)) == LOADER_OLD0, 'unexpected code at the list loader'
    struct.pack_into('>21I', rom, LOADER_OFF, *LOADER)
    assert list(struct.unpack_from('>8I', rom, ROM_OFF)) == OLD, 'unexpected code at the flag initialiser'
    struct.pack_into('>8I', rom, ROM_OFF, *NEW)
