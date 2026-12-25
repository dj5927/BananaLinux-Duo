# Private Lite ARMSX2 frame delivery regression

The regular Buildroot libpcsx2.a has the stock GSHeadless::NotePresented.
Replacing just Main.cpp.o added the frame descriptor check but left the
producer absent. The external presenter cannot display a buffer that the
engine never publishes. This can cause a first-frame timeout even when the
settings, pad and package-manifest tests pass.

Reject these two prior engine SHA256 values for this private framebuffer ABI.

* ac0909d3939702a1daece849b93a558fac7ac54660979605f5c64761288db837
* 738c39ec81f40d259a6739ff26fa0d0e72c0c41c789c90e7e030b02fee2f0d53

The second was also observed in a separate local .42 beta1 candidate.
Do not promote a candidate solely on its version or menu screenshots.

## Integration

Use the local private reviewed async recovery r2 archive and matching
ARMSX2 28dba6071d25398032d830eda9ce3f675ac0e645 build. The archive and
its GSHeadlessPresent.cpp.o member are pinned by linkfix.py. Keep the
current frontend with owner controls, private profiles and tempo changes.
In the isolated builder, just before executing its CMake-derived link
command from buildroot-build/pcsx2-sdl, apply the following.

```python
from linkfix import bind_publisher, check_engine, check_map
bind_publisher(link, archive, mapfile)
subprocess.run(link, cwd=build_directory, check=True)
check_map(mapfile, archive)
check_engine(executable)
```

Strip the result, regenerate its byte count and SHA256 in the component
manifest and check the extracted root again. Verify the exact executable
matches the stripped output. With the matching unmodified linker map run

    python3 -B check-link.py EXTRACTED_ENGINE ARCHIVE MAP ARM64_OBJDUMP

The pinned private experiment produced engine SHA256
89ab380d749cc1626e6c7a4538648ab2ec2fe12c926489d69a7dab47ff2a7957.
The additional disassembly check expects the reviewed AArch64 code shape
including inlining. Reassess for compiler changes. A string alone does
not prove the engine calls the producer.

## Offline tests

Copy check-publish.sh and test-publish.cpp into a fresh disposable directory.
Use absolute paths and a trusted matching local source tree.

    bash check-publish.sh GSHeadlessPresent.cpp ARM64_GXX ROOT

This extracts the actual frame publishing and completion selection functions,
supplies a fake GPU and runs the ARM64 harness under QEMU. It exercises a
real sealed memfd, stale/out-of-order completion, a saturated queue, two
640x360 pixel patterns, flipping and malformed buffers. The original 640x360
presentation size remains distinct from per-game internal resolution.
Physical Vulkan rendering, panel scanout, pad grabs and speed remain untested.
