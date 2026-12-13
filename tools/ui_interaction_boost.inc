class InteractionBoost final {
  public:
    InteractionBoost() {
        RecoverStaleFloor();
        RecoverStaleGpuFloor();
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
            std::string frequencies;
            if (affinity_changed_ && ReadControl(kPrimeMinFrequency, &original_cpu_min_) &&
                ReadControl(kPrimeMaxFrequency, &maximum) &&
                ReadControl("/sys/devices/system/cpu/cpufreq/policy6/scaling_available_frequencies", &frequencies) &&
                aera::FrequencyTableContains(frequencies, kInteractionCpuFloor) &&
                std::strtoull(original_cpu_min_.c_str(), nullptr, 10) < kInteractionCpuFloor &&
                std::strtoull(maximum.c_str(), nullptr, 10) >= kInteractionCpuFloor &&
                PublishLease(deadline_ms_)) {
                floor_changed_ = WriteControl(kPrimeMinFrequency, std::to_string(kInteractionCpuFloor));
                if (!floor_changed_) unlink(kLease);
            }
            if (affinity_changed_) ApplyGpuFloor();
            active_ = true;
            next_lease_ms_ = now + 250;
        } else if (now >= next_lease_ms_) {
            if (floor_changed_) {
                std::string current, maximum;
                if (ReadControl(kPrimeMinFrequency, &current) && ReadControl(kPrimeMaxFrequency, &maximum)) {
                    if (aera::OwnsCpuFloor(std::strtoull(current.c_str(), nullptr, 10),
                            std::strtoull(original_cpu_min_.c_str(), nullptr, 10),
                            kInteractionCpuFloor, std::strtoull(maximum.c_str(), nullptr, 10)))
                        PublishLease(deadline_ms_);
                    else {
                        floor_changed_ = false;
                        unlink(kLease);
                    }
                }
            }
            if (gpu_changed_) PublishGpuLease(deadline_ms_);
            next_lease_ms_ = now + 250;
        }
    }

    void Update() {
        if (active_ && MonotonicMilliseconds() >= deadline_ms_) Restore();
    }

    int InputWait(int requested_ms, bool gpu_frame_submitted) const {
        if (requested_ms == 1 && gpu_frame_submitted && active_ && floor_changed_ &&
            MonotonicMilliseconds() < deadline_ms_) return 0;
        return requested_ms;
    }

  private:
    static constexpr uint64_t kInteractionCpuFloor = aera::kUiInteractionCpuFloor;
    static constexpr char kLease[] = "/tmp/aera-ui-interaction-boost";
    static constexpr char kLeaseNext[] = "/tmp/aera-ui-interaction-boost.next";
    static constexpr char kGpuControl[] = "/sys/class/kgsl/kgsl-3d0/min_pwrlevel";
    static constexpr char kGpuLease[] = "/tmp/aera-ui-gpu-boost";
    static constexpr char kGpuLeaseNext[] = "/tmp/aera-ui-gpu-boost.next";

    static bool WriteLease(const char* path, const char* next, const std::string& data) {
        const int fd = open(next, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC | O_NOFOLLOW, 0600);
        if (fd < 0) return false;
        const bool complete = write(fd, data.data(), data.size()) == static_cast<ssize_t>(data.size());
        close(fd);
        if (!complete || rename(next, path) != 0) {
            unlink(next);
            return false;
        }
        return true;
    }

    static void RecoverStaleGpuFloor() {
        std::string saved;
        int owner = 0, original = -1, target = -1;
        unsigned long long frequency = 0, deadline = 0;
        if (!ReadControl(kGpuLease, &saved) ||
            std::sscanf(saved.c_str(), "%d %d %d %llu %llu", &owner, &original, &target, &frequency, &deadline) != 5 ||
            owner <= 0 || owner == getpid() || original < 0 || original >= 128 ||
            target < 0 || target >= original || frequency != aera::kUiInteractionGpuFrequency) return;
        std::string current;
        if (!ReadControl(kGpuControl, &current)) return;
        if (current == std::to_string(target) && !WriteControl(kGpuControl, std::to_string(original))) return;
        unlink(kGpuLease);
    }

    void ApplyGpuFloor() {
        std::string table, maximum;
        if (!ReadControl("/sys/class/kgsl/kgsl-3d0/gpu_available_frequencies", &table) ||
            !ReadControl(kGpuControl, &original_gpu_min_) ||
            !ReadControl("/sys/class/kgsl/kgsl-3d0/max_pwrlevel", &maximum)) return;
        const int level = aera::GpuFrequencyLevel(table, aera::kUiInteractionGpuFrequency);
        if (level < 0 || level < std::strtol(maximum.c_str(), nullptr, 10) ||
            level >= std::strtol(original_gpu_min_.c_str(), nullptr, 10)) return;
        gpu_target_ = std::to_string(level);
        if (!PublishGpuLease(deadline_ms_)) return;
        gpu_changed_ = WriteControl(kGpuControl, gpu_target_);
        if (!gpu_changed_) unlink(kGpuLease);
    }

    bool PublishGpuLease(uint64_t deadline) {
        return WriteLease(kGpuLease, kGpuLeaseNext, std::to_string(getpid()) + " " + original_gpu_min_ +
            " " + gpu_target_ + " " + std::to_string(aera::kUiInteractionGpuFrequency) + " " + std::to_string(deadline) + "\n");
    }

    static void RecoverStaleFloor() {
        std::string saved;
        int owner = 0;
        unsigned long long original = 0, target = 0, deadline = 0;
        if (!ReadControl(kLease, &saved) ||
            std::sscanf(saved.c_str(), "%d %llu %llu %llu", &owner, &original, &target, &deadline) != 4 ||
            owner <= 0 || owner == getpid() || original == 0 || original > kInteractionCpuFloor ||
            (target != kInteractionCpuFloor && target != 1497600)) return;
        std::string current, maximum;
        if (!ReadControl(kPrimeMinFrequency, &current) || !ReadControl(kPrimeMaxFrequency, &maximum)) return;
        if (aera::OwnsCpuFloor(std::strtoull(current.c_str(), nullptr, 10), original, target,
                std::strtoull(maximum.c_str(), nullptr, 10)) &&
            !WriteControl(kPrimeMinFrequency, std::to_string(original))) return;
        unlink(kLease);
    }

    bool PublishLease(uint64_t deadline) {
        const std::string data = std::to_string(getpid()) + " " + original_cpu_min_ +
            " " + std::to_string(kInteractionCpuFloor) + " " + std::to_string(deadline) + "\n";
        return WriteLease(kLease, kLeaseNext, data);
    }

    void Restore() {
        if (!active_) return;
        if (floor_changed_) {
            std::string current, maximum;
            const bool read = ReadControl(kPrimeMinFrequency, &current) && ReadControl(kPrimeMaxFrequency, &maximum);
            if (read && aera::OwnsCpuFloor(std::strtoull(current.c_str(), nullptr, 10),
                    std::strtoull(original_cpu_min_.c_str(), nullptr, 10), kInteractionCpuFloor,
                    std::strtoull(maximum.c_str(), nullptr, 10))) {
                if (WriteControl(kPrimeMinFrequency, original_cpu_min_)) unlink(kLease);
            } else if (read) unlink(kLease);
        }
        if (gpu_changed_) {
            std::string current;
            const bool read = ReadControl(kGpuControl, &current);
            if (read && current == gpu_target_) {
                if (WriteControl(kGpuControl, original_gpu_min_)) unlink(kGpuLease);
            } else if (read) unlink(kGpuLease);
        }
        if (affinity_changed_)
            sched_setaffinity(0, sizeof(original_affinity_), &original_affinity_);
        active_ = false;
        floor_changed_ = false;
        gpu_changed_ = false;
        affinity_changed_ = false;
    }

    cpu_set_t original_affinity_{};
    cpu_set_t prime_affinity_{};
    std::string original_cpu_min_;
    std::string original_gpu_min_;
    std::string gpu_target_;
    uint64_t deadline_ms_ = 0;
    uint64_t next_lease_ms_ = 0;
    bool affinity_valid_ = false;
    bool prime_valid_ = false;
    bool affinity_changed_ = false;
    bool floor_changed_ = false;
    bool gpu_changed_ = false;
    bool active_ = false;
};

