# Scripted mupen64plus run: inject controller keys, peek/poke RDRAM, screenshots, save states.
#   .venv/bin/python -I tools/m64.py <rom> "<frame>:<action>[:<arg>[:<arg>]];..."
# actions: down/up <key>   tap <key> [frames]   shot   save <file>   load <file>
#          peek <hexaddr> [words]   poke8/poke32 <hexaddr> <hexval>   hold8 <hexaddr> <hexval> (every frame from then on)
#          unhold <hexaddr>   stop
# keys: start a b z l r up down left right cl cr cu cd du dd dl dr
import sys, os, ctypes as C, struct
B = '/opt/homebrew/Cellar/mupen64plus/2.6.0'
KEYS = dict(start=40, a=225, b=224, z=29, l=27, r=6, left=80, right=79, up=82, down=81,
            cl=13, cr=15, cu=12, cd=14, du=26, dd=22, dl=4, dr=7)          # SDL2 scancodes of the default keyboard map
rom_path, script = sys.argv[1], sys.argv[2]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ev = {}
for item in filter(None, (s.strip() for s in script.replace('\n', ';').split(';'))):
    f, act, *args = item.split(':'); ev.setdefault(int(f), []).append((act, args))
last = max(ev)

core = C.CDLL(f'{B}/lib/libmupen64plus.dylib')
DBG = C.CFUNCTYPE(None, C.c_void_p, C.c_int, C.c_char_p)
STATE = C.CFUNCTYPE(None, C.c_void_p, C.c_int, C.c_int)
FRAME = C.CFUNCTYPE(None, C.c_uint)
quiet = os.environ.get('M64_QUIET', '1') == '1'
@DBG
def dbg(ctx, level, msg):
    if level <= (1 if quiet else 3): print('core:', msg.decode(errors='replace'), flush=True)
@STATE
def st(ctx, param, val): pass
core.CoreDoCommand.argtypes = [C.c_int, C.c_int, C.c_void_p]
core.DebugMemGetPointer.restype = C.c_void_p
def chk(e, what):
    if e: sys.exit(f'{what} failed: {e}')
chk(core.CoreStartup(0x020001, os.path.join(root, 'emu/cfg').encode(), os.path.join(root, 'emu/data').encode(), None, dbg, None, st), 'CoreStartup')
h = C.c_void_p()
core.ConfigOpenSection(b'Core', C.byref(h))
core.ConfigSetParameter(h, b'ScreenshotPath', 4, os.path.join(root, 'emu/shots').encode())
osd = C.c_int(0); core.ConfigSetParameter(h, b'OnScreenDisplay', 3, C.byref(osd))
rom = open(rom_path, 'rb').read()
chk(core.CoreDoCommand(1, len(rom), rom), 'ROM_OPEN')
plugins = []
for typ, name in ((2, 'video-rice'), (4, 'input-sdl'), (1, 'rsp-hle')):       # no audio plugin: silent
    p = C.CDLL(f'{B}/lib/mupen64plus/mupen64plus-{name}.dylib'); plugins.append(p)
    p.PluginStartup.argtypes = [C.c_void_p, C.c_void_p, DBG]
    chk(p.PluginStartup(core._handle, None, dbg), f'{name} startup')
    chk(core.CoreAttachPlugin(typ, C.c_void_p(p._handle)), f'{name} attach')

ram = None; holds = {}; releases = {}; keysdown = set(); cur = [0, 0.0]
def b8(a): return (a & 0x7fffff) ^ 3
def cmd(c, i=0, p=None): return core.CoreDoCommand(c, i, p)
@FRAME
def frame(n):
    global ram
    import time; cur[0] = n; cur[1] = time.time()
    if ram is None:
        ram = (C.c_ubyte * 0x800000).from_address(core.DebugMemGetPointer(1))
        z = C.c_int(0); cmd(17, 5, C.addressof(z))                              # speed limiter off
    for a, v in holds.items(): ram[b8(a)] = v
    for k in keysdown: cmd(13, k)          # the input plugin forgets injected keys, so re-send held ones every frame
    for k in releases.pop(n, []): cmd(14, k)
    for act, args in ev.get(n, []):
        if act == 'down': keysdown.add(KEYS[args[0]])
        elif act == 'up': keysdown.discard(KEYS[args[0]]); cmd(14, KEYS[args[0]])
        elif act == 'tap':
            cmd(13, KEYS[args[0]]); releases.setdefault(n + (int(args[1]) if len(args) > 1 else 8), []).append(KEYS[args[0]])
        elif act == 'shot': cmd(16)
        elif act == 'save': cmd(11, 1, os.path.join(root, 'emu', args[0]).encode())
        elif act == 'load': cmd(10, 0, os.path.join(root, 'emu', args[0]).encode())
        elif act == 'peek':
            a = int(args[0], 16); k = int(args[1]) if len(args) > 1 else 1
            o = a & 0x7fffff
            print(f'f{n} {a:08x}:', ' '.join(f'{struct.unpack_from("<I", ram, o + 4 * i)[0]:08x}' for i in range(k)), flush=True)
        elif act == 'peekp':                      # peekp <ptr addr> <offset>: 4 words at *(ptr) + offset
            q = struct.unpack_from('<I', ram, int(args[0], 16) & 0x7fffff)[0]
            if q >> 24 == 0x80: print(f'f{n} *{q:08x}+{args[1]}:', ' '.join(f'{struct.unpack_from("<I", ram, (q & 0x7fffff) + int(args[1], 16) + 4 * i)[0]:08x}' for i in range(4)), flush=True)
        elif act == 'poke8': ram[b8(int(args[0], 16))] = int(args[1], 16)
        elif act == 'poke32': struct.pack_into('<I', ram, int(args[0], 16) & 0x7fffff, int(args[1], 16))
        elif act == 'hold8': holds[int(args[0], 16)] = int(args[1], 16)
        elif act == 'unhold': holds.pop(int(args[0], 16), None)
        elif act == 'stop': cmd(6)
    if n > last + 30: cmd(6)
def watchdog():
    import time
    core.DebugGetCPUDataPtr.restype = C.c_void_p
    while True:
        time.sleep(1)
        if cur[1] and time.time() - cur[1] > float(os.environ.get('M64_STALL', '6')):
            pcp = C.cast(core.DebugGetCPUDataPtr(1), C.POINTER(C.c_uint32)); regp = C.cast(core.DebugGetCPUDataPtr(2), C.POINTER(C.c_int64))
            pcs = set()
            for _ in range(4000): pcs.add(pcp[0]); time.sleep(0.0005)
            print(f'STALL after frame {cur[0]}; pcs:', ' '.join(f'{x:08x}' for x in sorted(pcs)), flush=True)
            names = 'zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
            print(' '.join(f'{n}={regp[i] & 0xffffffff:08x}' for i, n in enumerate(names)), flush=True)
            for a in os.environ.get('M64_STALLPEEK', '').split(','):
                if a: o = int(a, 16) & 0x7fffff; print(f'{a}:', ' '.join(f'{struct.unpack_from("<I", ram, o + 4 * i)[0]:08x}' for i in range(8)), flush=True)
            import array; w = array.array('I', bytes(ram)); w.byteswap(); open(os.path.join(root, 'emu/stall.ram'), 'wb').write(w.tobytes())
            cmd(6); time.sleep(2); os._exit(0)
import threading; threading.Thread(target=watchdog, daemon=True).start()
cmd(15, 0, C.cast(frame, C.c_void_p))
chk(cmd(5), 'EXECUTE')
cmd(2); core.CoreShutdown()
