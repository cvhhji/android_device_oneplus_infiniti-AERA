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
cpu_set_t affinity;
bool affinity_failure = false;
constexpr char kPrimeMinFrequency[] = "/sys/devices/system/cpu/cpufreq/policy6/scaling_min_freq";
constexpr char kPrimeMaxFrequency[] = "/sys/devices/system/cpu/cpufreq/policy6/scaling_max_freq";

uint64_t MonotonicMilliseconds() { return now_ms; }

bool ReadControl(const char* path, std::string* value) {
    if (std::string(path) == kPrimeMinFrequency) *value = floor_value;
    else if (std::string(path) == kPrimeMaxFrequency) *value = ceiling_value;
    else if (std::string(path).find("related_cpus") != std::string::npos) *value = "6 7";
    else {
        std::ifstream input(path);
        std::getline(input, *value);
        return input.good() || !value->empty();
    }
    return true;
}

bool WriteControl(const char* path, const std::string& value) {
    assert(std::string(path) == kPrimeMinFrequency);
    floor_value = value;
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
    affinity_failure = false;
}

void Lease(int owner, uint64_t original, uint64_t deadline) {
    std::ofstream stream("/tmp/aera-ui-interaction-boost");
    stream << owner << ' ' << original << " 1497600 " << deadline << '\n';
}

}

int main() {
    constexpr char lease[] = "/tmp/aera-ui-interaction-boost";
    assert(access(lease, F_OK) != 0);
    Reset();
    {
        InteractionBoost boost;
        boost.Boost();
        assert(floor_value == "1497600");
        assert(CPU_COUNT(&affinity) == 2 && CPU_ISSET(6, &affinity) && CPU_ISSET(7, &affinity));
        now_ms += 500;
        boost.Boost();
        now_ms += 750;
        boost.Update();
        assert(floor_value == "1497600");
        now_ms += 251;
        boost.Update();
        assert(floor_value == "288000" && CPU_COUNT(&affinity) == 8);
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
    assert(!aera::RecoverExpiredUiBoost(now_ms, read, write));
    assert(floor_value == "1497600");
    now_ms += 1001;
    assert(aera::RecoverExpiredUiBoost(now_ms, read, write));
    assert(floor_value == "883200");
    floor_value = "691200";
    Lease(getpid(), 288000, now_ms - 1);
    assert(aera::RecoverExpiredUiBoost(now_ms, read, write));
    assert(floor_value == "691200");
    Lease(getpid(), 0, now_ms - 1);
    assert(!aera::RecoverExpiredUiBoost(now_ms, read, write));
    unlink(lease);
    puts("UI interaction, idle, thermal ceiling, external override and crash recovery checks passed");
}
