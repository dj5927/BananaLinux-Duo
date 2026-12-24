#include <cstdint>
#include <string>
#include <stdexcept>
#if !defined(__aarch64__) || !defined(__clang__) || !__has_attribute(preserve_most)
#error required native ARM64 Clang preserve_most
#endif
extern "C" __attribute__((preserve_most,noinline)) uint64_t preserve_most_witness(uint64_t n) {
  asm volatile("" ::: "x9", "x10", "x11", "x12", "x13", "x14", "x15");
  return n+1;
}
int main(int argc,char **argv) {
  std::string s=argv[0];
  if (argc<0) throw std::runtime_error(s);
  return static_cast<int>(preserve_most_witness(s.size()));
}
