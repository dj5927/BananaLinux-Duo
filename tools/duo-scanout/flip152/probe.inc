    int pixel=42;
#define cpu() bp_test_present(&pixel,3840,960,540,1)
    reset();enabled=0;overlap=0;
    assert(cpu()==0 && cpu()==0 && !bp_exact_test.pending && writes==2);
    reset();enabled=0;owner=0;overlap=1;
    assert(cpu()==0 && cpu()==0 && !bp_exact_test.pending);
    reset();enabled=0;overlap=1;writes=0;
    assert(cpu()==0 && bp_p[0].front==1 && !bp_exact_test.pending);
    for(unsigned i=2;i<=600;i++){
        assert(cpu()==0 && bp_exact_test.pending);
        assert((unsigned)bp_p[0].front==((i-1)&1) && bp_exact_test.token==i);
    }
    assert(writes==600 && submitted==600);
    assert(meter152.submitted==600 && meter152.confirmed==599);
    BP_Quit();
    assert(meter152.confirmed==600 && meter152.intervals==119 && meter152.longest==16667);
    assert(!bp_exact_test.pending && !bp_p[0].front && !bp_on);
    bp_on=1;
    reset();enabled=0;writes=0;
    assert(cpu()==0 && cpu()==0 && bp_exact_test.pending);
    ack=0;
    assert(cpu()<0 && cpu()<0 && writes==2 && submitted==2 && bp_exact_test.failed);
    assert(meter152.confirmed==1 && meter152.submitted==2);
    reset();enabled=0;writes=0;
    assert(cpu()==0);submit=0;
    assert(cpu()<0 && cpu()<0 && writes==2 && submitted==2 && bp_exact_test.failed);
    assert(meter152.confirmed==1 && meter152.submitted==1);
    reset();enabled=0;writes=0;
    assert(cpu()==0 && cpu()==0);
    enabled=1;assert(frame()==1 && !bp_exact_test.pending && drawn==1);
    puts("PASS 600 flips, exact ownership, exit drain, missing ack, failed submit and GPU transition");
    SDL_zero(meter152);
    for(unsigned i=0;i<=120;i++){
        ++meter152.submitted;
        record152(&meter152,1000000+(uint64_t)i*1000000/30);
    }
    record152(&meter152,8000000);
    record152(&meter152,7900000);
    record152(&meter152,0);
    assert(meter152.resets==3 && !meter152.intervals);
