#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <fcntl.h>
#include <sys/eventfd.h>
#include <unistd.h>

#include "../tools/gpu_present_fence.hpp"

int main() {
    aera::gpu::PresentFence fence;
    assert(fence.Wait(1) == 0);
    assert(!fence.Adopt(-1));
    int descriptor = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
    assert(descriptor >= 0 && fence.Adopt(descriptor));
    int second = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
    assert(second >= 0 && !fence.Adopt(second));
    close(second);
    assert(fence.Wait(1) == -ETIMEDOUT);
    assert(fcntl(descriptor, F_GETFD) >= 0);
    uint64_t ready = 1;
    assert(write(descriptor, &ready, sizeof(ready)) == static_cast<ssize_t>(sizeof(ready)));
    assert(fence.Wait(1) == 0);
    assert(fcntl(descriptor, F_GETFD) == -1 && errno == EBADF);
    assert(fence.Wait(1) == 0);
    descriptor = eventfd(1, EFD_CLOEXEC | EFD_NONBLOCK);
    assert(descriptor >= 0 && fence.Adopt(descriptor));
    assert(fence.Wait(1) == 0);
    int owned;
    {
        aera::gpu::PresentFence scoped;
        owned = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
        assert(owned >= 0 && scoped.Adopt(owned));
    }
    assert(fcntl(owned, F_GETFD) == -1 && errno == EBADF);
    puts("PASS: frame fence ownership, timeout, reuse gate and descriptor cleanup");
}
