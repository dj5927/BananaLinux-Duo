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
    BP_Quit();
    assert(!bp_exact_test.pending && !bp_p[0].front && !bp_on);
    bp_on=1;
    reset();enabled=0;writes=0;
    assert(cpu()==0 && cpu()==0 && bp_exact_test.pending);
    ack=0;
    assert(cpu()<0 && cpu()<0 && writes==2 && submitted==2 && bp_exact_test.failed);
    reset();enabled=0;writes=0;
    assert(cpu()==0);submit=0;
    assert(cpu()<0 && cpu()<0 && writes==2 && submitted==2 && bp_exact_test.failed);
    reset();enabled=0;writes=0;
    assert(cpu()==0 && cpu()==0);
    enabled=1;assert(frame()==1 && !bp_exact_test.pending && drawn==1);
    puts("PASS 600 flips, exact ownership, exit drain, missing ack, failed submit and GPU transition");
