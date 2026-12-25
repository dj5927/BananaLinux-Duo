/* SPDX-License-Identifier: MIT
 * Ordinary file flock/PID/metadata fixture. No physical power or media calls.
 */
#define _GNU_SOURCE
#include "../private_ota_hold.h"
#include <assert.h>
#include <ftw.h>
#include <sys/wait.h>

static void mk(const char *p) { assert(mkdir(p,0755)==0); }
static void put(const char *p,const void *b,size_t n,int mode)
{
    if(access(p,F_OK)==0)assert(chmod(p,0644)==0);
    int fd=open(p,O_CREAT|O_TRUNC|O_WRONLY,0644);assert(fd>=0);
    assert(write(fd,b,n)==(ssize_t)n);assert(fchmod(fd,(mode_t)mode)==0);close(fd);
}
static void text(const char *p,const char *v,int mode){put(p,v,strlen(v),mode);}
static int remove_fixture(const char *p,const struct stat *s,int kind,struct FTW *walk)
{ (void)s;(void)kind;(void)walk;return remove(p); }

int main(void)
{
    char root[]="/tmp/banana-ota-hold-fixture-XXXXXX";assert(mkdtemp(root));
    char d[PATH_MAX],run[PATH_MAX],proc[PATH_MAX],p[PATH_MAX],lock[PATH_MAX],pid_dir[PATH_MAX],fd_dir[PATH_MAX],fd7[PATH_MAX],cmdline[PATH_MAX],awake[PATH_MAX];
    assert(pot_path(p,sizeof p,root,"/etc"));mk(p);
    assert(pot_path(d,sizeof d,root,"/etc/banana"));mk(d);
    assert(pot_path(run,sizeof run,root,"/run"));mk(run);
    assert(pot_path(proc,sizeof proc,root,"/proc"));mk(proc);
    uid_t uid=getuid();gid_t gid=getgid();
#define FILE(name,v,mode) do{assert(pot_path(p,sizeof p,d,"/" name));text(p,v,mode);}while(0)
    FILE("board","duolite\n",0644);
    FILE("update-family","duolite-rgds-v1\n",0644);
    FILE("owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n",0644);
    FILE("private-ota-enabled","duolite-private-local-ota-test-v1\n",0444);
    FILE("private-ota-identity.json","{\"fixture\":true}\n",0444);
    FILE("private-ota-public.pem","-----BEGIN PUBLIC KEY-----\nfixture\n-----END PUBLIC KEY-----\n",0444);
    assert(pot_path(lock,sizeof lock,run,"/update-apply.lock"));text(lock,"",0644);
    assert(pot_path(p,sizeof p,run,"/update-status"));text(p,"writing 50%\n",0644);
    assert(!private_ota_hold_at(root,run,proc,uid,gid)); /* stale status, free lock */

    int ready[2],release[2];assert(pipe(ready)==0 && pipe(release)==0);
    pid_t pid=fork();assert(pid>=0);
    if(pid==0) {
        close(ready[0]);close(release[1]);
        int f=open(lock,O_RDONLY);assert(f>=0);
        assert(flock(f,LOCK_EX|LOCK_NB)==0);
        assert(write(ready[1],"x",1)==1);
        char byte; (void)read(release[0],&byte,1);close(f);_exit(0);
    }
    close(ready[1]);close(release[0]);char byte;assert(read(ready[0],&byte,1)==1);close(ready[0]);
    int n=snprintf(pid_dir,sizeof pid_dir,"%s/%ld",proc,(long)pid);assert(n>0 && (size_t)n<sizeof pid_dir);mk(pid_dir);
    assert(pot_path(fd_dir,sizeof fd_dir,pid_dir,"/fd"));mk(fd_dir);
    assert(pot_path(fd7,sizeof fd7,fd_dir,"/7"));assert(symlink(lock,fd7)==0);
    assert(pot_path(cmdline,sizeof cmdline,pid_dir,"/cmdline"));
    const char real_cmd[]="/bin/sh\0/usr/libexec/banana/update-duolite-rgds\0apply-private-local-signed\0/data/banana/updates/banana-duolite-rgds-0.8.0.41-beta4.update.tar";
    put(cmdline,real_cmd,sizeof real_cmd,0644);
    assert(pot_path(awake,sizeof awake,run,"/awake.pid"));
    char pid_text[64];snprintf(pid_text,sizeof pid_text,"%ld\n",(long)pid);text(awake,pid_text,0644);
    assert(private_ota_hold_at(root,run,proc,uid,gid));
    /* Kernel lock and matching fixture proc row, even if a background job
       overwrote the convenience awake PID. Not the mere awake/status file. */
    text(awake,"1\n",0644);
    assert(private_ota_hold_at(root,run,proc,uid,gid));
    assert(!private_ota_hold_at(root,run,"/proc",uid,gid)); /* real child is not updater cmdline */
    FILE("update-enabled","duolite-rgds-v1\n",0644);
    assert(!private_ota_hold_at(root,run,proc,uid,gid));assert(unlink(p)==0);
    FILE("private-ota-enabled","duolite-private-local-ota-test-v1\n",0644);
    assert(!private_ota_hold_at(root,run,proc,uid,gid));
    FILE("private-ota-enabled","duolite-private-local-ota-test-v1\n",0444);
    const char other[]="/bin/sh\0/usr/libexec/banana/update-duolite-rgds\0check\0wrong";
    put(cmdline,other,sizeof other,0644);
    assert(!private_ota_hold_at(root,run,proc,uid,gid));
    put(cmdline,real_cmd,sizeof real_cmd,0644);
    assert(unlink(fd7)==0);
    assert(pot_path(p,sizeof p,run,"/not-lock"));text(p,"",0644);assert(symlink(p,fd7)==0);
    assert(!private_ota_hold_at(root,run,proc,uid,gid));
    assert(unlink(fd7)==0 && symlink(lock,fd7)==0);
    assert(private_ota_hold_at(root,run,proc,uid,gid));
    assert(private_ota_voluntary_power_reason("power held"));
    assert(!private_ota_voluntary_power_reason("battery empty"));
    assert(!private_ota_voluntary_power_reason("thermal emergency"));
    int lid=0;
    assert(private_ota_lid_hold_once(&lid) && lid==1);
    assert(!private_ota_lid_hold_once(&lid)); /* repeated closed-lid poll */
    lid=0; /* existing ordinary lid-open path resets the hold */
    assert(private_ota_lid_hold_once(&lid) && lid==1);
    assert(!pot_pid("1\n") && !pot_pid("123junk") && !pot_pid("99999999999999999999"));
    assert(write(release[1],"x",1)==1);close(release[1]);
    int rc;assert(waitpid(pid,&rc,0)==pid && WIFEXITED(rc) && WEXITSTATUS(rc)==0);
    assert(!private_ota_hold_at(root,run,proc,uid,gid)); /* exited writer + stale status */
    assert(nftw(root,remove_fixture,16,FTW_DEPTH|FTW_PHYS)==0);
    puts("PASS exact immutable private profile + real held flock + matching live writer; stale/foreign/critical negatives");
}
