class InteractionBoost final {
  public:
    InteractionBoost() {
        RecoverStaleFloor();
        affinity_valid_ = sched_getaffinity(0, sizeof(original_affinity_), &original_affinity_) == 0;
        if (affinity_valid_) operation_affinity::Remember(original_affinity_);
        CPU_ZERO(&prime_affinity_);
        std::string related;
        int first = -1, second = -1;
        if (affinity_valid_ && ReadControl("/sys/devices/system/cpu/cpufreq/policy6/related_cpus", &related)) {
            const int count = std::sscanf(related.c_str(), "%d %d", &first, &second);
            if (count > 0 && first >= 0 && first < CPU_SETSIZE && CPU_ISSET(first, &original_affinity_))
                CPU_SET(first, &prime_affinity_);
            if (count > 1 && second >= 0 && second < CPU_SETSIZE && CPU_ISSET(second, &original_affinity_))
                CPU_SET(second, &prime_affinity_);
        }
        prime_valid_ = CPU_COUNT(&prime_affinity_) > 0;
    }

    ~InteractionBoost() { Restore(); }

    void Boost() { BoostFor(1000); }

    void BoostFor(uint64_t duration_ms) {
        const uint64_t now = MonotonicMilliseconds();
        deadline_ms_ = now + std::clamp<uint64_t>(duration_ms, 1, 1500);
        if (!active_) {
            affinity_changed_ = prime_valid_ &&
                sched_setaffinity(0, sizeof(prime_affinity_), &prime_affinity_) == 0;
            std::string maximum;
            if (affinity_changed_ && ReadControl(kPrimeMinFrequency, &original_cpu_min_) &&
                ReadControl(kPrimeMaxFrequency, &maximum) &&
                std::strtoull(original_cpu_min_.c_str(), nullptr, 10) < kInteractionCpuFloor &&
                std::strtoull(maximum.c_str(), nullptr, 10) >= kInteractionCpuFloor &&
                PublishLease(deadline_ms_)) {
                floor_changed_ = WriteControl(kPrimeMinFrequency, "1497600");
                if (!floor_changed_) unlink(kLease);
            }
            active_ = true;
            next_lease_ms_ = now + 250;
        } else if (floor_changed_ && now >= next_lease_ms_) {
            PublishLease(deadline_ms_);
            next_lease_ms_ = now + 250;
        }
    }

    void Update() {
        if (active_ && MonotonicMilliseconds() >= deadline_ms_) Restore();
    }

  private:
    static constexpr uint64_t kInteractionCpuFloor = 1497600;
    static constexpr char kLease[] = "/tmp/aera-ui-interaction-boost";
    static constexpr char kLeaseNext[] = "/tmp/aera-ui-interaction-boost.next";

    static void RecoverStaleFloor() {
        std::string saved;
        int owner = 0;
        unsigned long long original = 0, target = 0, deadline = 0;
        if (!ReadControl(kLease, &saved) ||
            std::sscanf(saved.c_str(), "%d %llu %llu %llu", &owner, &original, &target, &deadline) != 4 ||
            owner <= 0 || owner == getpid() || original == 0 || original > kInteractionCpuFloor ||
            target != kInteractionCpuFloor) return;
        std::string current;
        if (!ReadControl(kPrimeMinFrequency, &current)) return;
        if (current == "1497600" &&
            !WriteControl(kPrimeMinFrequency, std::to_string(original))) return;
        unlink(kLease);
    }

    bool PublishLease(uint64_t deadline) {
        const std::string data = std::to_string(getpid()) + " " + original_cpu_min_ +
            " 1497600 " + std::to_string(deadline) + "\n";
        const int fd = open(kLeaseNext, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC | O_NOFOLLOW, 0600);
        if (fd < 0) return false;
        const bool complete = write(fd, data.data(), data.size()) == static_cast<ssize_t>(data.size());
        close(fd);
        if (!complete || rename(kLeaseNext, kLease) != 0) {
            unlink(kLeaseNext);
            return false;
        }
        return true;
    }

    void Restore() {
        if (!active_) return;
        if (floor_changed_) {
            std::string current;
            const bool read = ReadControl(kPrimeMinFrequency, &current);
            if (read && current == "1497600") {
                if (WriteControl(kPrimeMinFrequency, original_cpu_min_)) unlink(kLease);
            } else if (read) unlink(kLease);
        }
        if (affinity_changed_)
            sched_setaffinity(0, sizeof(original_affinity_), &original_affinity_);
        active_ = false;
        floor_changed_ = false;
        affinity_changed_ = false;
    }

    cpu_set_t original_affinity_{};
    cpu_set_t prime_affinity_{};
    std::string original_cpu_min_;
    uint64_t deadline_ms_ = 0;
    uint64_t next_lease_ms_ = 0;
    bool affinity_valid_ = false;
    bool prime_valid_ = false;
    bool affinity_changed_ = false;
    bool floor_changed_ = false;
    bool active_ = false;
};

