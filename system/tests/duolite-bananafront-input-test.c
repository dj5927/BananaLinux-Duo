// Includes the exact package-patched evdev parser. A pipe is each device;
// only EVIOCGID and EVIOCGABS are supplied by the recorded DTS/driver fixture.
// Build with the pinned, patched BF src:
// cc -O2 -std=gnu11 -I"$BF/src" -ffunction-sections -fdata-sections -Wl,--gc-sections //   system/tests/duolite-bananafront-input-test.c "$BF/src/util.c" -o test-lite-bf-input
#ifndef BF_INPUT_SOURCE
#define BF_INPUT_SOURCE "input.c"
#endif
#include BF_INPUT_SOURCE
#include <assert.h>
#include <stdarg.h>

struct fixture { int r, w; };
static int known_id = -1, actions, last_action;
static const char lite_name[] = "Retroid Pocket Duo Lite Gamepad";
static void hotkey(int id, bool down, bool f)
{
    if (down && f) { ++actions; last_action=id; }
}

int ioctl(int fd, unsigned long req, ...)
{
    va_list ap; va_start(ap,req); void* out=va_arg(ap,void*); va_end(ap);
    if (req == EVIOCGID) {
        *(struct input_id*)out=(struct input_id){.bustype=BUS_USB,
            .vendor=fd==known_id ? 0x2f24 : 0x2022,.product=1,.version=1};
        return 0;
    }
    for (unsigned k=0;k<4;++k) {
        static const int code[]={ABS_X,ABS_Y,ABS_RX,ABS_RY};
        if (req==EVIOCGABS(code[k])) {
            *(struct input_absinfo*)out=(struct input_absinfo){.minimum=-850,.maximum=850};
            return 0;
        }
    }
    errno=EINVAL;
    return -1;
}

static void bit(unsigned long* a, unsigned b) {
    a[b/(8*sizeof(long))]|=1ul << (b%(8*sizeof(long)));
}

static struct fixture node(const char* name, int type, bool real_id)
{
    int p[2];
    unsigned long keys[KEY_MAX/(8*sizeof(long))+1]={0}, abs[ABS_MAX/(8*sizeof(long))+1]={0};
    assert(pipe2(p,O_NONBLOCK|O_CLOEXEC)==0);
    if (real_id) known_id=p[0];
    if (type==0) bit(keys,KEY_VOLUMEUP); // admitted jack/volume/GPIO input, not a pad
    else {
        static const unsigned code[]={BTN_DPAD_UP,BTN_DPAD_DOWN,BTN_DPAD_LEFT,BTN_DPAD_RIGHT,
            BTN_NORTH,BTN_WEST,BTN_EAST,BTN_SOUTH,BTN_TL,BTN_TR,BTN_START,BTN_SELECT,
            BTN_MODE,BTN_THUMBL,BTN_THUMBR,BTN_TL2,BTN_TR2};
        for (unsigned i=0;i<sizeof(code)/sizeof(code[0]);++i) bit(keys,code[i]);
        bit(abs,ABS_X); bit(abs,ABS_Y); bit(abs,ABS_RX); bit(abs,ABS_RY);
        if (type==2) {bit(keys,BTN_TOUCH);bit(abs,ABS_MT_POSITION_X);}
    }
    add_dev(p[0],name,keys,abs);
    return (struct fixture){p[0],p[1]};
}

static void event(struct fixture f, unsigned short type, unsigned short code, int value)
{
    const struct input_event ev[2]={{.type=type,.code=code,.value=value},
        {.type=EV_SYN,.code=SYN_REPORT}};
    assert(write(f.w,ev,sizeof(ev))==sizeof(ev)); bf_input_read(f.r); bf_input_poll();
}
static void key(struct fixture f, unsigned short code, int value) { event(f,EV_KEY,code,value); }
static bool pressed(unsigned p, unsigned id) { return bf_input_state(p,RETRO_DEVICE_JOYPAD,0,id)!=0; }
static void begin(const char* model)
{
    setenv("BANANAFRONT_INPUT","/dev/null",1); // no real evdev node
    if (model) setenv("BANANAFRONT_DUOLITE_PAD",model,1);
    else unsetenv("BANANAFRONT_DUOLITE_PAD");
    bf_input_open(hotkey);
}
static void end(void) {
    bf_input_close();
    memset(pbuttons,0,sizeof(pbuttons)); memset(game_buttons,0,sizeof(game_buttons));
    memset(paxes,0,sizeof(paxes));
    hotkey_down=hotkey_used=raw_mode=false;
    known_id=-1; actions=0;
}
static int port_of(struct fixture f) {
    for (int i=0;i<ndevs;++i) if (devs[i].fd==f.r) return devs[i].port;
    return -1;
}
#define BTN(role) RETRO_DEVICE_ID_JOYPAD_##role

int main(void)
{
    begin("1");
    struct fixture jack=node("RetroidPocketDuoLite Headset Jack",0,false);
    struct fixture pad=node(lite_name,1,true);
    key(pad,BTN_EAST,1);
#ifdef EXPECT_BASELINE_BUG
    assert(port_of(jack)==0 && port_of(pad)==1 && !pressed(0,BTN(A)) && pressed(1,BTN(A)));
    key(pad,BTN_EAST,0); key(pad,BTN_MODE,1); key(pad,BTN_NORTH,1);
    assert(actions==0);
    puts("REPRO: headset first takes P1; real Lite pad A is P2 only and F+X is ignored");
    return 0;
#else
    assert(port_of(jack)==0 && port_of(pad)==0 && pressed(0,BTN(A)) && !pressed(1,BTN(A)));
    struct fixture touch=node("Lite touchscreen",2,false);
    assert(port_of(touch)<0); close(touch.w);
    key(pad,BTN_EAST,0);
    const char profile[]="8,9,2,3,4,5,6,7,0,1,3,8,12,13,14,15";
    bf_input_set_profile(profile,"left_forced");
    const int codes[]={BTN_EAST,BTN_SOUTH,BTN_NORTH,BTN_WEST};
    const unsigned nintendo[]={BTN(A),BTN(B),BTN(X),BTN(Y)};
    const unsigned xbox[]={BTN(B),BTN(A),BTN(Y),BTN(X)};
    for (int forced_xbox=0;forced_xbox<=1;++forced_xbox) {
        bf_input_set_pad(forced_xbox,forced_xbox,true);
        bf_input_set_face_layout(forced_xbox ? "xbox" : "nintendo");
        for (unsigned i=0;i<4;++i) {
            const unsigned expected=(forced_xbox ? xbox : nintendo)[i];
            key(pad,codes[i],1); assert(pressed(0,expected));
            for (unsigned j=0;j<4;++j) if (nintendo[j]!=expected) assert(!pressed(0,nintendo[j]));
            key(pad,codes[i],0); assert(!pressed(0,expected));
        }
        key(pad,BTN_TL,1); assert(pressed(0,BTN(START))); key(pad,BTN_TL,0);
        key(pad,BTN_TR,1); assert(pressed(0,BTN(A))); key(pad,BTN_TR,0); // non-face sources stay editable
        event(pad,EV_ABS,ABS_X,850); assert(pressed(0,BTN(RIGHT)));
        assert(!bf_input_state(0,RETRO_DEVICE_ANALOG,RETRO_DEVICE_INDEX_ANALOG_LEFT,RETRO_DEVICE_ID_ANALOG_X));
        event(pad,EV_ABS,ABS_X,0); assert(!pressed(0,BTN(RIGHT)));
        event(pad,EV_ABS,ABS_RX,-850);
        assert(bf_input_state(0,RETRO_DEVICE_ANALOG,RETRO_DEVICE_INDEX_ANALOG_RIGHT,RETRO_DEVICE_ID_ANALOG_X)==-32767);
    }
    // Neither Xbox, nor a saved remap should change printed F+X.
    key(pad,BTN_MODE,1); key(pad,BTN_NORTH,1);
    assert(actions==1 && last_action==BTN(X) && !pressed(0,BTN(X)) && !pressed(0,BTN(Y)));
    key(pad,BTN_NORTH,0); key(pad,BTN_MODE,0); assert(actions==1);
    key(pad,BTN_MODE,1); key(pad,BTN_MODE,0); assert(actions==2 && last_action==BF_HK_ALONE);
    bf_input_set_job_mask(1u<<BTN(L2));
    key(pad,BTN_TL2,1); assert(!pressed(0,BTN(L2))); key(pad,BTN_TL2,0);
    bf_input_set_job_mask(0);
    bf_input_set_pad(false,false,true); bf_input_set_face_layout("individual");
    key(pad,BTN_EAST,1); assert(pressed(0,BTN(B))); key(pad,BTN_EAST,0);
    close(jack.w); close(pad.w); end();

    begin("1");
    // Same name but wrong VID: not P1 priority. A real late pad preempts it.
    struct fixture usb=node(lite_name,1,false);
    assert(port_of(usb)==0); key(usb,BTN_DPAD_LEFT,1);
    pad=node(lite_name,1,true);
    assert(port_of(pad)==0 && port_of(usb)==1);
    bf_input_poll();
    assert(!pressed(0,BTN(LEFT)) && pressed(1,BTN(LEFT)));
    key(usb,BTN_MODE,1); key(usb,BTN_MODE,0);
    assert(!actions);
    bf_input_set_profile(NULL,"off"); bf_input_set_face_layout("nintendo");
    key(pad,BTN_SOUTH,1); assert(pressed(0,BTN(B)) && !pressed(1,BTN(B)));
    close(usb.w); close(pad.w); end();

    // Legacy devices retain their original order when the Lite lane is not selected.
    for (int unknown=0;unknown<=1;++unknown) {
        begin(unknown ? "other" : NULL);
        jack=node("legacy GPIO volume",0,false);
        pad=node(lite_name,1,true);
        assert(port_of(jack)==0 && port_of(pad)==1);
        close(jack.w); close(pad.w); end();
    }
    puts("PASS: actual BF evdev parser, Lite P1, late exact ID, Nintendo/Xbox/individual, hotkeys, sticks, touch, legacy isolation");
    return 0;
#endif
}
