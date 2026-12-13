#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <fstream>
#include <sched.h>
#include <string>
#include <unistd.h>

#include "../thermalguard/UiBoostLease.hpp"

namespace {

uint64_t now_ms = 100;
std::string floor_value = "288000";
std::string ceiling_value = "4723200";
std::string gpu_value = "25";
std::string gpu_ceiling = "0";
std::string cpu_table;
std::string gpu_table;
cpu_set_t affinity;
bool affinity_failure = false;
bool cpu_read_failure = false;
constexpr char kPrimeMinFrequency[] = "/sys/devices/system/cpu/cpufreq/policy6/scaling_min_freq";
constexpr char kPrimeMaxFrequency[] = "/sys/devices/system/cpu/cpufreq/policy6/scaling_max_freq";

uint64_t MonotonicMilliseconds() { return now_ms; }

bool ReadControl(const char* path, std::string* value) {
    if (cpu_read_failure && (std::string(path) == kPrimeMinFrequency ||
                            std::string(path) == kPrimeMaxFrequency)) return false;
    if (std::string(path) == kPrimeMinFrequency) *value = floor_value;
    else if (std::string(path) == kPrimeMaxFrequency) *value = ceiling_value;
    else if (std::string(path).find("scaling_available_frequencies") != std::string::npos) *value = cpu_table;
    else if (std::string(path).find("gpu_available_frequencies") != std::string::npos) *value = gpu_table;
    else if (std::string(path).find("/min_pwrlevel") != std::string::npos) *value = gpu_value;
    else if (std::string(path).find("/max_pwrlevel") != std::string::npos) *value = gpu_ceiling;
    else if (std::string(path).find("related_cpus") != std::string::npos) *value = "6 7";
    else {
        std::ifstream input(path);
        std::getline(input, *value);
        return input.good() || !value->empty();
    }
    return true;
}

bool WriteControl(const char* path, const std::string& value) {
    if (std::string(path) == kPrimeMinFrequency) floor_value = value;
    else {
        assert(std::string(path).find("/min_pwrlevel") != std::string::npos);
        gpu_value = value;
    }
    return true;
}

namespace operation_affinity {
void Remember(const cpu_set_t&) {}
}

int GetAffinity(pid_t, size_t, cpu_set_t* value) { *value = affinity; return 0; }
int SetAffinity(pid_t, size_t, const cpu_set_t* value) {
    if (affinity_failure) return -1;
    affinity = *value;
    return 0;
}

#define sched_getaffinity GetAffinity
#define sched_setaffinity SetAffinity
#include "../tools/ui_interaction_boost.inc"
#undef sched_getaffinity
#undef sched_setaffinity

void Reset() {
    CPU_ZERO(&affinity);
    for (int cpu = 0; cpu < 8; ++cpu) CPU_SET(cpu, &affinity);
    floor_value = "288000";
    ceiling_value = "4723200";
    gpu_value = "25";
    gpu_ceiling = "0";
    cpu_table = "288000 1497600 " + std::to_string(aera::kUiInteractionCpuFloor) + " 4723200";
    gpu_table = "1200000000 " + std::to_string(aera::kUiInteractionGpuFrequency) + " 160000000";
    affinity_failure = false;
    cpu_read_failure = false;
}

void Lease(int owner, uint64_t original, uint64_t deadline, uint64_t target = 1497600) {
    std::ofstream stream("/tmp/aera-ui-interaction-boost");
    stream << owner << ' ' << original << ' ' << target << ' ' << deadline << '\n';
}

}

int main() {
    constexpr char lease[] = "/tmp/aera-ui-interaction-boost";
    constexpr char gpu_lease[] = "/tmp/aera-ui-gpu-boost";
    assert(access(lease, F_OK) != 0);
    Reset();
    {
        InteractionBoost boost;
        assert(boost.InputWait(1, true) == 1);
        boost.Boost();
        assert(boost.InputWait(1, true) == 0);
        assert(boost.InputWait(1, false) == 1);
        assert(boost.InputWait(0, true) == 0);
        assert(boost.InputWait(2, true) == 2);
        assert(boost.InputWait(250, true) == 250);
        assert(boost.InputWait(-1, true) == -1);
        now_ms += 1000;
        assert(boost.InputWait(1, true) == 1);
        boost.Update();
        assert(boost.InputWait(1, true) == 1);
        assert(floor_value == "288000" && gpu_value == "25" && CPU_COUNT(&affinity) == 8);
    }
    Reset();
    ceiling_value = "1152000";
    {
        InteractionBoost boost;
        boost.Boost();
        assert(boost.InputWait(1, true) == 1);
    }
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        assert(floor_value == std::to_string(aera::kUiInteractionCpuFloor));
        assert(gpu_value == "1");
        assert(CPU_COUNT(&affinity) == 2 && CPU_ISSET(6, &affinity) && CPU_ISSET(7, &affinity));
        now_ms += 500;
        boost.Boost();
        now_ms += 750;
        boost.Update();
        assert(floor_value == std::to_string(aera::kUiInteractionCpuFloor));
        now_ms += 251;
        boost.Update();
        assert(floor_value == "288000" && CPU_COUNT(&affinity) == 8);
        assert(gpu_value == "25" && access(gpu_lease, F_OK) != 0);
        assert(access(lease, F_OK) != 0);
        boost.BoostFor(30000);
        now_ms += 1501;
        boost.Update();
        assert(floor_value == "288000");
        boost.Boost();
    }
    assert(floor_value == "288000" && CPU_COUNT(&affinity) == 8);
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        floor_value = "921600";
        now_ms += 2000;
        boost.Update();
        assert(floor_value == "921600");
    }
    Reset();
    ceiling_value = "1152000";
    { InteractionBoost boost; boost.Boost(); assert(floor_value == "288000"); }
    assert(CPU_COUNT(&affinity) == 8);
    Reset();
    cpu_table = "288000 1497600";
    { InteractionBoost boost; boost.Boost(); assert(floor_value == "288000"); }
    assert(gpu_value == "25");
    Reset();
    gpu_table = "1200000000 160000000";
    { InteractionBoost boost; boost.Boost(); assert(gpu_value == "25"); }
    Reset();
    gpu_ceiling = "2";
    { InteractionBoost boost; boost.Boost(); assert(gpu_value == "25"); }
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        gpu_value = "3";
        now_ms += 1501;
        boost.Update();
        assert(gpu_value == "3");
    }
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        now_ms += 1501;
        auto read_gpu = [](int64_t* value) { *value = std::stoll(gpu_value); return true; };
        auto write_gpu = [](int64_t value) { gpu_value = std::to_string(value); return true; };
        assert(aera::RecoverExpiredUiGpuBoost(now_ms, read_gpu, write_gpu));
        assert(gpu_value == "25");
    }
    assert(access(gpu_lease, F_OK) != 0);
    Reset();
    affinity_failure = true;
    { InteractionBoost boost; boost.Boost(); assert(floor_value == "288000"); }
    Reset();
    floor_value = "1497600";
    Lease(2147483646, 288000, now_ms + 1000);
    { InteractionBoost boost; assert(floor_value == "288000"); }
    floor_value = "1497600";
    Lease(getpid(), 883200, now_ms + 1000);
    auto read = [](int64_t* value) { *value = std::stoll(floor_value); return true; };
    auto write = [](int64_t value) { floor_value = std::to_string(value); return true; };
    auto read_ceiling = [](int64_t* value) { *value = std::stoll(ceiling_value); return true; };
    assert(!aera::RecoverExpiredUiBoost(now_ms, read, write, read_ceiling));
    assert(floor_value == "1497600");
    now_ms += 1001;
    assert(aera::RecoverExpiredUiBoost(now_ms, read, write, read_ceiling));
    assert(floor_value == "883200");
    floor_value = "691200";
    Lease(getpid(), 288000, now_ms - 1);
    assert(aera::RecoverExpiredUiBoost(now_ms, read, write, read_ceiling));
    assert(floor_value == "691200");
    Lease(getpid(), 0, now_ms - 1);
    assert(!aera::RecoverExpiredUiBoost(now_ms, read, write, read_ceiling));
    unlink(lease);
    const uint64_t target = aera::kUiInteractionCpuFloor;
    const uint64_t cap = target == 3859200 ? 3129600 : 2496000;
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        assert(!aera::ReleaseUiBoostBeforeThermalCap(target, read, write));
        assert(floor_value == std::to_string(target) && access(lease, F_OK) == 0);
        assert(aera::ReleaseUiBoostBeforeThermalCap(cap, read, write));
        ceiling_value = std::to_string(cap);
        assert(floor_value == "288000" && access(lease, F_OK) != 0);
        now_ms += 300;
        boost.Boost();
        assert(access(lease, F_OK) != 0);
        ceiling_value = "4723200";
        now_ms += 1501;
        boost.Update();
        assert(floor_value == "288000" && gpu_value == "25" && CPU_COUNT(&affinity) == 8);
    }
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        floor_value = ceiling_value = std::to_string(cap);
        now_ms += 300;
        boost.Boost();
        assert(access(lease, F_OK) == 0);
        now_ms += 1501;
        boost.Update();
        assert(floor_value == "288000" && access(lease, F_OK) != 0);
    }
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        floor_value = ceiling_value = std::to_string(cap);
        now_ms += 1501;
        assert(aera::RecoverExpiredUiBoost(now_ms, read, write, read_ceiling));
        assert(floor_value == "288000");
    }
    Reset();
    floor_value = ceiling_value = "1152000";
    Lease(2147483646, 288000, now_ms + 1000);
    { InteractionBoost boost; assert(floor_value == "288000"); }
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        cpu_read_failure = true;
        now_ms += 300;
        boost.Boost();
        assert(access(lease, F_OK) == 0);
        cpu_read_failure = false;
        now_ms += 1501;
        boost.Update();
        assert(floor_value == "288000" && access(lease, F_OK) != 0);
    }
    Reset();
    Lease(getpid(), 288000, now_ms - 1, target);
    floor_value = ceiling_value = std::to_string(cap);
    auto failed_read = [](int64_t*) { return false; };
    auto failed_write = [](int64_t) { return false; };
    assert(!aera::RecoverExpiredUiBoost(now_ms, read, write, failed_read));
    assert(access(lease, F_OK) == 0);
    assert(!aera::RecoverExpiredUiBoost(now_ms, read, failed_write, read_ceiling));
    assert(access(lease, F_OK) == 0);
    assert(aera::RecoverExpiredUiBoost(now_ms, read, write, read_ceiling));
    assert(floor_value == "288000");
    Lease(getpid(), 288000, now_ms - 1, target);
    floor_value = "921600";
    ceiling_value = std::to_string(cap);
    assert(!aera::ReleaseUiBoostBeforeThermalCap(cap, read, write));
    assert(aera::RecoverExpiredUiBoost(now_ms, read, write, read_ceiling));
    assert(floor_value == "921600");
    assert(aera::GpuFrequencyLevel("100 200", 100) == -1);
    assert(aera::GpuFrequencyLevel("200 100", 150) == -1);
    puts("UI CPU/GPU interaction, hardware tables, idle, thermal ceilings, external overrides and crash recovery checks passed");
}
