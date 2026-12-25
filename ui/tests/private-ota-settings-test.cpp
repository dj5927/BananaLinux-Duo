// SPDX-License-Identifier: MIT
// Fixture for visibility/path guards only; no device or actual owner key.
#include "../src/private_ota_settings.h"
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>

int main() {
    namespace fs = std::filesystem;
    namespace P = banana::private_ota_settings;
    char dirname[]="/tmp/banana-private-ota-ui-XXXXXX";
    auto root=std::string(::mkdtemp(dirname));
    auto d=root+"/etc/banana/";
    fs::create_directories(d);
    ::chmod((root+"/etc").c_str(),0755);
    ::chmod((root+"/etc/banana").c_str(),0755);
    auto put=[&](const std::string& name,const std::string& data,int mode) {
        auto f=d+name;
        if(fs::exists(f))::chmod(f.c_str(),0644);
        std::ofstream(f,std::ios::binary)<<data;
        ::chmod(f.c_str(),mode);
    };
    auto visible=[&](){return P::profile(root,getuid(),getgid());};
    put("board","duolite\n",0644);put("update-family","duolite-rgds-v1\n",0644);
    put("owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n",0644);
    assert(!visible());
    put("private-ota-enabled","duolite-private-local-ota-test-v1\n",0444);
    put("private-ota-identity.json","{\"fixture\":true}\n",0444);
    assert(!visible());
    // This only tests display gating. The Python scanner refuses this
    // synthetic material and independently verifies the actual key/identity.
    put("private-ota-public.pem","-----BEGIN PUBLIC KEY-----\nfixture\n-----END PUBLIC KEY-----\n",0444);
    assert(visible());
    put("update-enabled","duolite-rgds-v1\n",0644);assert(!visible());fs::remove(d+"update-enabled");
    put("owner-root-incomplete","fixture\n",0644);assert(!visible());fs::remove(d+"owner-root-incomplete");
    ::chmod((d+"private-ota-identity.json").c_str(),0644);assert(!visible());::chmod((d+"private-ota-identity.json").c_str(),0444);
    put("board","duo\n",0644);assert(!visible());put("board","duolite\n",0644);assert(visible());
    fs::rename(d+"private-ota-public.pem",d+"public-fixture");
    fs::create_symlink("public-fixture",d+"private-ota-public.pem");assert(!visible());
    assert(P::packagePath("/data/banana/updates/banana-duolite-rgds-0.8.0.41-beta4.update.tar"));
    assert(!P::packagePath("/data/banana/updates/banana-duolite-rgds-evil;touch.update.tar"));
    assert(!P::packagePath("/data/banana/updates/banana-duolite-rgds-../file.update.tar"));
    assert(!P::packagePath("/data/banana/updates/banana-duo-0.8.0.41-beta4.update.tar"));
    assert(!P::packagePath("/tmp/banana-duolite-rgds-0.8.0.41-beta4.update.tar"));
    P::StatusStamp before;
    auto status=root+"/update-status", next=root+"/status-new";
    std::ofstream(status)<<"done old\n";::chmod(status.c_str(),0644);
    assert(P::captureStatus(status,before,getuid(),getgid()));
    assert(P::freshStatus(status,before,getuid(),getgid()).empty());
    assert(fs::exists(status)); // never unlink the other writer's status
    std::ofstream(next)<<"done next\n";::chmod(next.c_str(),0644);fs::rename(next,status);
    assert(P::freshStatus(status,before,getuid(),getgid())=="done next\n");
    ::chmod(status.c_str(),0666);
    assert(P::freshStatus(status,before,getuid(),getgid()).empty());
    fs::remove(status);fs::create_symlink("nonexistent",status);
    assert(!P::captureStatus(status,before,getuid(),getgid()));
    fs::remove_all(root);
    std::cout<<"PASS private-only visibility and canonical local package-path guards\n";
}
