int main(int argc,char**argv){
    if(argc!=3)return 1;
    mode=atoi(argv[2]);
    banana::Sound s(argv[1],true,true);
    s.prime();
    for(int i=0;i<1200 && stage==0;++i)std::this_thread::sleep_for(1ms);
    if(stage!=1)return 2;
    suspended=mode!=0;
    s.prime();
    s.play("scroll");
    stage=2;
    if(mode==5){
        for(int i=0;i<1000 && stage!=3;++i)std::this_thread::sleep_for(1ms);
        if(stage!=3)return 4;
        s.releaseForGuest(false,false);
        stage=4;
    } else for(int i=0;i<500 && frames<1679;++i)std::this_thread::sleep_for(1ms);
    if(mode!=5)s.release(false);
    if(!s.waitReleased(1000))return 3;
    printf("%d %d %d %d %d %08x\n",mode,checks.load(),prepares.load(),invalid.load(),frames.load(),hash.load());
}
