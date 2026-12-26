static void publish(){
    FILE *p=fopen("route.new","w");
    if(!p)abort();
    fputs("pcm.!default { type pipewire }\n",p);
    if(fclose(p)||rename("route.new","route.conf"))abort();
}
int main(int argc,char**argv){
    if(argc!=3)return 1;
    int scenario=atoi(argv[2]);
    remove("route.conf");
    banana::Sound s(argv[1],true,true);
    if(scenario==0)publish();
    if(scenario==1 || scenario==2){
        s.prime();
        std::this_thread::sleep_for(1390ms);
    }
    s.play("scroll");
    if(scenario==1 || scenario==2)std::this_thread::sleep_for(260ms);
    if(scenario==2 || scenario==4)s.release(false);
    if(scenario==3)std::this_thread::sleep_for(1650ms);
    if(scenario==5)std::this_thread::sleep_for(10ms);
    auto start=std::chrono::steady_clock::now();
    if(scenario!=0)publish();
    for(int i=0;i<450 && frames<1679;++i)std::this_thread::sleep_for(1ms);
    auto elapsed=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-start);
    s.release(false);
    if(!s.waitReleased(1000))return 2;
    printf("%d %d %08x %lld\n",scenario,frames.load(),hash.load(),(long long)elapsed.count());
}
