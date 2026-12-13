#pragma once

#include <cstdint>
#include <fstream>
#include <unistd.h>
#include "InteractionQos.hpp"

namespace aera {

template <typename ReadFloor, typename WriteFloor, typename ReadCeiling>
bool RecoverExpiredUiBoost(uint64_t now, ReadFloor read_floor, WriteFloor write_floor,
                          ReadCeiling read_ceiling, const char* path = "/tmp/aera-ui-interaction-boost") {
    int owner = 0;
    uint64_t original = 0, target = 0, deadline = 0;
    std::ifstream lease(path);
    if (!(lease >> owner >> original >> target >> deadline) || owner <= 0 ||
        original == 0 || original > target ||
        (target != 1497600 && target != kUiInteractionCpuFloor) || deadline == 0 || now < deadline)
        return false;
    int64_t current = 0;
    if (!read_floor(&current)) return false;
    int64_t ceiling = 0;
    if (!read_ceiling(&ceiling)) return false;
    if (OwnsCpuFloor(current, original, target, ceiling) && !write_floor(original)) return false;
    unlink(path);
    return true;
}

template <typename ReadFloor, typename WriteFloor>
bool ReleaseUiBoostBeforeThermalCap(uint64_t ceiling, ReadFloor read_floor, WriteFloor write_floor,
                                   const char* path = "/tmp/aera-ui-interaction-boost") {
    int owner = 0;
    uint64_t original = 0, target = 0, deadline = 0;
    std::ifstream lease(path);
    if (!(lease >> owner >> original >> target >> deadline) || owner <= 0 || original == 0 ||
        original > target || (target != 1497600 && target != kUiInteractionCpuFloor) ||
        ceiling >= target || deadline == 0) return false;
    int64_t current = 0;
    if (!read_floor(&current) || current != static_cast<int64_t>(target)) return false;
    if (!write_floor(original)) return false;
    unlink(path);
    return true;
}

template <typename ReadLevel, typename WriteLevel>
bool RecoverExpiredUiGpuBoost(uint64_t now, ReadLevel read_level, WriteLevel write_level,
                              const char* path = "/tmp/aera-ui-gpu-boost") {
    int owner = 0;
    int original = -1, target = -1;
    uint64_t frequency = 0, deadline = 0;
    std::ifstream lease(path);
    if (!(lease >> owner >> original >> target >> frequency >> deadline) || owner <= 0 ||
        original < 0 || target < 0 || original >= 128 || target >= original ||
        frequency != kUiInteractionGpuFrequency || deadline == 0 || now < deadline) return false;
    int64_t current = 0;
    if (!read_level(&current)) return false;
    if (current == target && !write_level(original)) return false;
    unlink(path);
    return true;
}

}
