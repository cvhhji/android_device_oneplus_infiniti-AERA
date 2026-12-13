from pathlib import Path
import shutil
import sys


def replace_once(text, old, new, path):
    if text.count(new) == 1 and old not in text.replace(new, "", 1):
        return text
    if text.count(old) != 1:
        raise ValueError("UI CPU policy anchor changed: " + str(path))
    return text.replace(old, new, 1)


def patch(android):
    root = Path(android) / "bootable/recovery"
    runner = root / "aeraui/core/runner.cpp"
    governor = root / "twrp-functions.cpp"
    engine = root / "aeraui/core/engine.cpp"
    api = root / "aeraui/include/aeraui/engine.hpp"
    text = runner.read_text(encoding="utf-8")
    marker = "    static constexpr uint64_t kInteractionCpuFloor = aera::kUiInteractionCpuFloor;"
    text = replace_once(text, "#include <cstdlib>\n", "#include <cstdlib>\n#include <cstdio>\n#include <cstdint>\n", runner)
    text = replace_once(text, '#include "operation_affinity.hpp"\n',
                        '#include "operation_affinity.hpp"\n#include "interaction_qos.hpp"\n', runner)
    text = replace_once(text, "    char data[64]{};", "    char data[4096]{};", runner)
    if marker not in text:
        start = text.index("constexpr char kPrimeMaxFrequency[] =")
        end = text.index("uint64_t MonotonicMilliseconds()", start)
        text = text[:start] + (
            'constexpr char kPrimeMaxFrequency[] =\n'
            '    "/sys/devices/system/cpu/cpufreq/policy6/scaling_max_freq";\n\n'
        ) + text[end:]
        start = text.index("        /* Boot and decryption have no continuous touch stream")
        end = text.index("        if (hardware.power_down", start)
        text = text[:start] + text[end:]
    start = text.index("class InteractionBoost final {")
    end = text.index("std::atomic<bool> gBackendReady", start)
    replacement = Path(__file__).with_name("ui_interaction_boost.inc").read_text(encoding="utf-8")
    text = text[:start] + replacement + text[end:]
    if "kGpuMinPowerLevel" in text or "performance.Boost();\n        if (hardware.power_down" in text:
        raise ValueError("An unbounded or GPU frequency boost remains")
    original = governor.read_text(encoding="utf-8")
    changed = replace_once(original,
        'std::vector<string> governors = {"schedutil", "interactive", "ondemand", "conservative"};',
        'std::vector<string> governors = {"walt", "schedutil", "interactive", "ondemand", "conservative"};', governor)
    engine_text = engine.read_text(encoding="utf-8")
    engine_text = replace_once(engine_text,
        "  uint32_t RunFrame() {\n    if (!initialized_)",
        "  uint32_t RunFrame() {\n    gpu_frame_submitted_ = false;\n    if (!initialized_)", engine)
    engine_text = replace_once(engine_text,
        "  bool gpu_accelerated_ = false;\n",
        "  bool gpu_accelerated_ = false;\n  bool gpu_frame_submitted_ = false;\n", engine)
    engine_text = replace_once(engine_text,
        """        if (!self->gpu_renderer_.Present(display)) {
          __android_log_print(ANDROID_LOG_ERROR, kLogTag,
                              "Adreno rejected the LVGL frame");
        } else {
          self->TrackSubmittedFrame();""",
        """        if (!self->gpu_renderer_.Present(display)) {
          __android_log_print(ANDROID_LOG_ERROR, kLogTag,
                              "Adreno rejected the LVGL frame");
        } else {
          self->gpu_frame_submitted_ = true;
          self->TrackSubmittedFrame();""", engine)
    engine_text = replace_once(engine_text,
        "  Action TakeAction() {\n",
        """  bool TakeGpuFrameSubmission() {
    const bool submitted = gpu_frame_submitted_;
    gpu_frame_submitted_ = false;
    return submitted;
  }

  Action TakeAction() {
""", engine)
    engine_text = replace_once(engine_text,
        "uint32_t Engine::RunFrame() { return impl_->RunFrame(); }\n",
        "uint32_t Engine::RunFrame() { return impl_->RunFrame(); }\n"
        "bool Engine::TakeGpuFrameSubmission() { return impl_->TakeGpuFrameSubmission(); }\n", engine)
    api_text = replace_once(api.read_text(encoding="utf-8"),
        "    uint32_t RunFrame();\n",
        "    uint32_t RunFrame();\n    bool TakeGpuFrameSubmission();\n", api)
    text = replace_once(text,
        "        int result = ev_get(&event, wait_ms);",
        "        const int input_wait_ms = performance.InputWait(wait_ms, engine.TakeGpuFrameSubmission());\n"
        "        int result = ev_get(&event, input_wait_ms);", runner)
    runner.write_text(text, encoding="utf-8", newline="\n")
    governor.write_text(changed, encoding="utf-8", newline="\n")
    engine.write_text(engine_text, encoding="utf-8", newline="\n")
    api.write_text(api_text, encoding="utf-8", newline="\n")
    shutil.copyfile(Path(__file__).resolve().parents[1] / "thermalguard/InteractionQos.hpp",
                    runner.with_name("interaction_qos.hpp"))


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
