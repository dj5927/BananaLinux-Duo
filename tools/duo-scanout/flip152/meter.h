/* SPDX-License-Identifier: Zlib */
struct flip_meter {
    uint64_t submitted, confirmed, first, last, longest;
    unsigned intervals, resets;
};
static struct flip_meter meter152;

static void record152(struct flip_meter *m, uint64_t stamp)
{
    uint64_t gap;
    ++m->confirmed;
    if (!stamp || !m->last || stamp<=m->last || stamp-m->last>500000) {
        if (m->last || !stamp) ++m->resets;
        m->last=m->first=stamp;
        m->longest=m->intervals=0;
        return;
    }
    gap=stamp-m->last;
    m->last=stamp;
    if (gap>m->longest) m->longest=gap;
    if (++m->intervals==120) {
        fprintf(stderr,"duo-flip submitted=%llu confirmed=%llu intervals=%u drm_fps=%.2f max_ms=%.3f resets=%u\n",
                (unsigned long long)m->submitted,(unsigned long long)m->confirmed,m->intervals,
                1000000.0*m->intervals/(stamp-m->first),m->longest/1000.0,m->resets);
        m->first=stamp;
        m->longest=m->intervals=0;
    }
}
static int event152(const void *data,size_t n,uint64_t token,uint32_t crtc)
{
    struct drm_event_vblank ev;
    if (!banana_test_flip_event(data,n,token,crtc)) return 0;
    memcpy(&ev,data,sizeof ev);
    record152(&meter152,ev.tv_usec<1000000 ? (uint64_t)ev.tv_sec*1000000+ev.tv_usec : 0);
    return 1;
}
