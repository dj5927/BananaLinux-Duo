// Includes the exact package-patched evdev parser. A pipe is each device;
// EVIOCGID, EVIOCGPHYS and EVIOCGABS are supplied by the exact DTS/driver fixture.
// Build with the pinned, patched BF src:
// cc -O2 -std=gnu11 -I"$BF/src" -ffunction-sections -fdata-sections -Wl,--gc-sections //   system/tests/sm7750-bananafront-input-test.c "$BF/src/util.c" -o test-sm7750-bf-input
#ifndef BF_INPUT_SOURCE
#define BF_INPUT_SOURCE "input.c"
#endif
#include BF_INPUT_SOURCE
#include <assert.h>
#include <stdarg.h>

struct fixture { int r, w; };
static int known_id = -1, actions, last_action;
static bool simulated_plus;
static const char sm_name[] = "Retroid Pocket Duo Gamepad";
static void hotkey(int id, bool down, bool f)
{
    if (down && f) { ++actions; last_action=id; }
}

int ioctl(int fd, unsigned long req, ...)
{
    va_list ap; va_start(ap,req); void* out=va_arg(ap,void*); va_end(ap);
    if (req == EVIOCGID) {
        *(struct input_id*)out=(struct input_id){.bustype=BUS_USB,
            .vendor=fd==known_id ? 0x2022 : 0x2f24,.product=0x3001,.version=0};
        return 0;
    }
    if (req == EVIOCGPHYS(127)) {
        const char *phys = fd == known_id ? "rsinput-gamepad/input0" : "usb-external/input0";
        strcpy(out, phys);
        return (int)strlen(phys) + 1;
    }
    if (req == EVIOCGABS(ABS_Z) || req == EVIOCGABS(ABS_RZ)) {
        *(struct input_absinfo*)out=(struct input_absinfo){.minimum=0,.maximum=1900,.flat=30};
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
            BTN_MODE,BTN_THUMBL,BTN_THUMBR};
        for (unsigned i=0;i<sizeof(code)/sizeof(code[0]);++i) bit(keys,code[i]);
        bit(abs,ABS_X); bit(abs,ABS_Y); bit(abs,ABS_RX); bit(abs,ABS_RY);
        if (simulated_plus) { bit(keys,BTN_TL2); bit(keys,BTN_TR2); }
        else { bit(abs,ABS_Z); bit(abs,ABS_RZ); }
        if (type==2) {bit(keys,BTN_TOUCH);bit(abs,ABS_MT_POSITION_X);}
        if (type==3) {bit(keys,KEY_A); bit(keys,KEY_Z); bit(keys,KEY_SPACE); bit(keys,KEY_ENTER);}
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
    simulated_plus = model && !strcmp(model, "retroid-duo-lite-plus");
    if (model) setenv("BANANAFRONT_SM7750_PAD",model,1);
    else unsetenv("BANANAFRONT_SM7750_PAD");
    unsetenv("BANANA_FACE_LAYOUT");
    setenv("BANANAFRONT_SM7750_TOP_ONLY", "1", 1);
    bf_input_open(hotkey);
    // Synthetic internal state only. Production bf_sm_admitted() is never
    // bypassed through an environment fixture and no marker is fabricated.
    sm_pad=model&&(!strcmp(model,"retroid-duo"))?BF_SM_DUO:
           model&&(!strcmp(model,"retroid-duo-lite-plus"))?BF_SM_PLUS:BF_SM_OTHER;
    sm_force_face=false;
}
static void end(void) {
    bf_input_close();
    bf_input_set_profile(NULL, NULL);
    bf_input_set_pad(false, false, false);
    bf_input_set_job_mask(0);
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

static void check_model(const char *model)
{
    begin(model);
    struct fixture jack=node("Retroid Pocket Duo Headset Jack",0,false);
    struct fixture pad=node(sm_name,1,true);
    key(pad,BTN_EAST,1);
    assert(port_of(jack)==0 && port_of(pad)==0 && pressed(0,BTN(A)) && !pressed(1,BTN(A)));
    struct fixture touch=node("SM7750 touchscreen",2,false);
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
    if (simulated_plus) key(pad,BTN_TL2,1);
    else event(pad,EV_ABS,ABS_Z,965);
    assert(!pressed(0,BTN(L2)));
    if (simulated_plus) key(pad,BTN_TL2,0);
    else event(pad,EV_ABS,ABS_Z,0);
    bf_input_set_job_mask(0);
    if (simulated_plus) key(pad,BTN_TL2,1);
    else event(pad,EV_ABS,ABS_Z,965);
    assert(pressed(0,BTN(L2)));
    assert(bf_input_state(0,RETRO_DEVICE_ANALOG,RETRO_DEVICE_INDEX_ANALOG_BUTTON,BTN(L2)) ==
           (simulated_plus ? INT16_MAX : INT16_MAX/2));
    if (simulated_plus) key(pad,BTN_TL2,0);
    else event(pad,EV_ABS,ABS_Z,0);
    bf_input_raw(true);
    key(pad,BTN_EAST,1);
    int raw_code, raw_value;
    assert(bf_input_raw_take(&raw_code,&raw_value) && raw_code == BTN_EAST && raw_value == 1);
    assert(!pressed(0,BTN(A)) && !pressed(0,BTN(B)));
    bf_input_raw(false);
    bf_input_set_pad(false,false,true); bf_input_set_face_layout("individual");
    key(pad,BTN_EAST,1); assert(pressed(0,BTN(B))); key(pad,BTN_EAST,0);
    close(jack.w); close(pad.w); end();

    begin(model);
    // Same name but wrong VID: P1 is reserved even before the native pad appears.
    struct fixture usb=node(sm_name,1,false);
    assert(port_of(usb)==1); key(usb,BTN_DPAD_LEFT,1);
    pad=node(sm_name,1,true);
    assert(port_of(pad)==0 && port_of(usb)==1);
    bf_input_poll();
    assert(!pressed(0,BTN(LEFT)) && pressed(1,BTN(LEFT)));
    key(usb,BTN_MODE,1); key(usb,BTN_MODE,0);
    assert(!actions);
    bf_input_set_profile(NULL,"off"); bf_input_set_face_layout("nintendo");
    key(pad,BTN_SOUTH,1); assert(pressed(0,BTN(B)) && !pressed(1,BTN(B)));
    key(pad,BTN_SOUTH,0);
    struct fixture kb=node("Typing keyboard",3,false);
    bf_input_set_profile(profile,"off"); bf_input_set_face_layout("nintendo");
    key(pad,BTN_SOUTH,1); key(kb,KEY_Z,1);
    assert(pressed(0,BTN(B)) && pressed(0,BTN(A))); // keyboard B still remaps to A
    key(pad,BTN_SOUTH,0);
    assert(!pressed(0,BTN(B)) && pressed(0,BTN(A)));
    key(kb,KEY_Z,0);
    close(kb.w);
    close(usb.w); close(pad.w); end();

    // Native candidate with exact name/VID but opposite trigger ABI does not take P1.
    begin(model);
    usb=node("external",1,false);
    simulated_plus=!simulated_plus;
    pad=node(sm_name,1,true);
    assert(port_of(usb)==1 && port_of(pad)==2);
    close(usb.w); close(pad.w); end();

    begin(model);
    struct fixture external[4];
    for (int i=0;i<4;++i) external[i]=node("external",1,false);
    pad=node(sm_name,1,true);
    assert(port_of(pad)==0 && port_of(external[3])==NPORT);
    for (int i=0;i<3;++i) assert(port_of(external[i])==i+1);
    key(external[3],BTN_SOUTH,1); assert(!pressed(0,BTN(B)) && !pressed(3,BTN(B)));
    key(pad,BTN_SOUTH,1);
    close(pad.w); bf_input_read(pad.r); bf_input_poll();
    assert(!pressed(0,BTN(B)));
    for (int i=0;i<4;++i) close(external[i].w);
    end();
}

int main(void)
{
    check_model("retroid-duo");
    check_model("retroid-duo-lite-plus");
    // Legacy devices retain their original order when no SM7750 lane is selected.
    for (int unknown=0;unknown<=1;++unknown) {
        begin(unknown ? "other" : NULL);
        struct fixture jack=node("legacy GPIO volume",0,false);
        struct fixture pad=node(sm_name,1,true);
        assert(port_of(jack)==0 && port_of(pad)==1);
        close(jack.w); close(pad.w); end();
    }
    begin("retroid-duo");
    unsetenv("BANANAFRONT_SM7750_TOP_ONLY");
    bf_input_open(hotkey);
    struct fixture jack=node("gpiokeys",0,false), pad=node(sm_name,1,true);
    assert(port_of(pad)==1);
    close(jack.w); close(pad.w); end();
    puts("PASS actual BF evdev parser: both native P1 profiles, exact late ID, all layouts, mixed-source remaps, hotkeys, sticks, triggers, raw pause, legacy isolation");
    return 0;
}
