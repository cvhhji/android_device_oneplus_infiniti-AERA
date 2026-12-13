#pragma once

#include <cerrno>
#include <mutex>
#include <poll.h>
#include <unistd.h>

namespace aera::gpu {

class PresentFence final {
  public:
    ~PresentFence() { if (fd_ >= 0) close(fd_); }
    PresentFence() = default;
    PresentFence(const PresentFence&) = delete;
    PresentFence& operator=(const PresentFence&) = delete;

    int Wait(int timeout_ms = 1000) {
        std::lock_guard<std::mutex> lock(mutex_);
        if (fd_ < 0) return 0;
        pollfd event{fd_, POLLIN, 0};
        int result;
        do { result = poll(&event, 1, timeout_ms); } while (result < 0 && errno == EINTR);
        if (result == 0) return -ETIMEDOUT;
        if (result < 0) return -errno;
        if ((event.revents & POLLIN) == 0) return -EIO;
        close(fd_);
        fd_ = -1;
        return 0;
    }

    bool Adopt(int fd) {
        std::lock_guard<std::mutex> lock(mutex_);
        if (fd < 0 || fd_ >= 0) return false;
        fd_ = fd;
        return true;
    }

  private:
    int fd_ = -1;
    std::mutex mutex_;
};

}
