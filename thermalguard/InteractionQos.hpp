#pragma once

#include <cstdint>
#include <sstream>
#include <string>

namespace aera {

constexpr uint64_t kUiInteractionCpuFloor = 3129600;
constexpr uint64_t kUiInteractionGpuFrequency = 578000000;

inline bool OwnsCpuFloor(uint64_t current, uint64_t original, uint64_t target, uint64_t ceiling) {
    return current == target || (original < current && current < target && current == ceiling);
}

inline bool FrequencyTableContains(const std::string& table, uint64_t wanted) {
    std::istringstream stream(table);
    uint64_t frequency;
    while (stream >> frequency)
        if (frequency == wanted) return true;
    return false;
}

inline int GpuFrequencyLevel(const std::string& table, uint64_t wanted) {
    std::istringstream stream(table);
    uint64_t frequency;
    int result = -1;
    int level = 0;
    uint64_t previous = UINT64_MAX;
    while (stream >> frequency) {
        if (frequency == 0 || frequency >= previous || level >= 128) return -1;
        if (frequency == wanted) result = level;
        previous = frequency;
        ++level;
    }
    return stream.eof() ? result : -1;
}

}
