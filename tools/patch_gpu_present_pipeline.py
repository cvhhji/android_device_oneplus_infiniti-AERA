from pathlib import Path
import shutil
import sys


def replace_once(text, old, new, path):
    if new in text:
        return text
    if text.count(old) != 1:
        raise ValueError("GPU presentation source anchor changed: " + str(path))
    return text.replace(old, new, 1)


def patch(android):
    root = Path(android) / "bootable/recovery"
    drm = root / "minuitwrp/graphics_drm.cpp"
    header = root / "minuitwrp/include/minuitwrp/minui.h"
    renderer = root / "aeraui/core/gpu_renderer.cpp"
    original = {path: path.read_text(encoding="utf-8") for path in (drm, header, renderer)}
    pending = original.copy()

    def replace(path, before, after):
        pending[path] = replace_once(pending[path], before, after, path)

    replace(drm, '#include "graphics.h"\n', '#include "graphics.h"\n#include "gpu_present_fence.hpp"\n')
    replace(drm, "static int drm_fd = -1;\n", """static int drm_fd = -1;
static aera::gpu::PresentFence present_fence;
static bool async_present_supported = true;

int gr_drm_wait_present(void) {
    return present_fence.Wait();
}
""")
    replace(drm, "static int update_plane_fb(uint32_t fb_id) {", """bool gr_drm_supports_native_fence(void) {
  if (!async_present_supported || !crtc_res.props || !crtc_res.props_info) return false;
  bool output = false;
  for (uint32_t i = 0; i < crtc_res.props->count_props; ++i)
    if (crtc_res.props_info[i] && !strcmp(crtc_res.props_info[i]->name, "OUT_FENCE_PTR")) output = true;
  for (uint32_t i = 0; i < number_of_lms; ++i) {
    const auto& plane = plane_res[i];
    if (!plane.plane || !plane.props || !plane.props_info) return false;
    bool input = false;
    for (uint32_t j = 0; j < plane.props->count_props; ++j)
      if (plane.props_info[j] && !strcmp(plane.props_info[j]->name, "IN_FENCE_FD")) input = true;
    if (!input) return false;
  }
  return output;
}

static int update_plane_fb(uint32_t fb_id, bool asynchronous = false, int input_fence = -1) {
  if (gr_drm_wait_present() != 0) return -EIO;""")
    replace(drm, "    atomic_populate_fingerprint(i, atomic_req);\n  }\n\n  /* Commit changes */",
            """    atomic_populate_fingerprint(i, atomic_req);
    if (input_fence >= 0) {
      const uint32_t property = find_plane_prop_id(plane_res[i].plane->plane_id, "IN_FENCE_FD", plane_res);
      if (!property || drmModeAtomicAddProperty(atomic_req, plane_res[i].plane->plane_id,
          property, static_cast<uint64_t>(input_fence)) < 0) {
        drmModeAtomicFree(atomic_req);
        return -EINVAL;
      }
    }
  }

  /* Commit changes */""")
    before = """  ret = drmModeAtomicCommit(drm_fd, atomic_req,
                 DRM_MODE_ATOMIC_ALLOW_MODESET, NULL);"""
    after = """  int out_fence = -1;
  uint32_t fence_property = 0;
  if (asynchronous && async_present_supported) {
    for (uint32_t i = 0; i < crtc_res.props->count_props; ++i) {
      if (crtc_res.props_info[i] && !strcmp(crtc_res.props_info[i]->name, "OUT_FENCE_PTR")) {
        fence_property = crtc_res.props_info[i]->prop_id;
        break;
      }
    }
    if (fence_property != 0) {
      if (drmModeAtomicAddProperty(atomic_req, main_monitor_crtc->crtc_id,
          fence_property, reinterpret_cast<uint64_t>(&out_fence)) < 0) {
        drmModeAtomicFree(atomic_req);
        return -EINVAL;
      }
      ret = drmModeAtomicCommit(drm_fd, atomic_req,
          DRM_MODE_ATOMIC_ALLOW_MODESET | DRM_MODE_ATOMIC_NONBLOCK, nullptr);
      if (ret == 0 && out_fence >= 0 && present_fence.Adopt(out_fence)) {
        drmModeAtomicFree(atomic_req);
        return 0;
      }
      if (out_fence >= 0) close(out_fence);
      if (ret == 0) {
        drmModeAtomicFree(atomic_req);
        return -EIO;
      }
      drmModeAtomicAddProperty(atomic_req, main_monitor_crtc->crtc_id,
                              fence_property, 0);
    }
    async_present_supported = false;
    printf("AERA GPU asynchronous present unavailable; using blocking commits\\n");
  }
  ret = drmModeAtomicCommit(drm_fd, atomic_req,
                 DRM_MODE_ATOMIC_ALLOW_MODESET, nullptr);"""
    replace(drm, before, after)
    replace(drm, "int gr_drm_present(gr_surface buffer) {",
            "static int present_surface(gr_surface buffer, bool asynchronous, int input_fence = -1) {")
    replace(drm, "\tif (!surface || update_plane_fb(surface->fb_id) != 0) return -1;",
            "\tif (!surface || update_plane_fb(surface->fb_id, asynchronous, input_fence) != 0) return -1;")
    anchor = "gr_surface gr_drm_get_presented_surface(void) {"
    replace(drm, anchor, """int gr_drm_present(gr_surface buffer) {
    return present_surface(buffer, false);
}

int gr_drm_present_fenced(gr_surface buffer, int input_fence) {
    return present_surface(buffer, true, input_fence);
}

""" + anchor)
    replace(drm, "static void drm_blank(minui_backend* backend __unused, bool blank) {\n",
            "static void drm_blank(minui_backend* backend __unused, bool blank) {\n  if (gr_drm_wait_present() != 0) return;\n")
    replace(drm, "static void drm_exit(minui_backend* backend __unused) {\n",
            "static void drm_exit(minui_backend* backend __unused) {\n    if (gr_drm_wait_present() != 0) return;\n")
    replace(drm, "static GRSurface* drm_flip(minui_backend* backend __unused) {\n",
            "static GRSurface* drm_flip(minui_backend* backend __unused) {\n    if (gr_drm_wait_present() != 0) return draw_buf;\n")
    replace(drm, "extern \"C\" int gr_drm_release_imported_scanout_buffer(gr_surface buffer) {\n",
            "extern \"C\" int gr_drm_release_imported_scanout_buffer(gr_surface buffer) {\n\tif (gr_drm_wait_present() != 0) return -EIO;\n")
    replace(drm, anchor + "\n", anchor + "\n\tif (gr_drm_wait_present() != 0) return nullptr;\n")
    replace(header, "int gr_drm_present(gr_surface buffer);\n",
            "int gr_drm_present(gr_surface buffer);\nint gr_drm_present_fenced(gr_surface buffer, int input_fence);\nbool gr_drm_supports_native_fence(void);\nint gr_drm_wait_present(void);\n")
    replace(renderer, "  glFinish();\n  const GLenum present_error = glGetError();",
            """  int input_fence = -1;
  if (gr_drm_supports_native_fence()) {
    using CreateSync = EGLSyncKHR (*)(EGLDisplay, EGLenum, const EGLint*);
    using DuplicateFence = EGLint (*)(EGLDisplay, EGLSyncKHR);
    using DestroySync = EGLBoolean (*)(EGLDisplay, EGLSyncKHR);
    auto create = reinterpret_cast<CreateSync>(eglGetProcAddress("eglCreateSyncKHR"));
    auto duplicate = reinterpret_cast<DuplicateFence>(eglGetProcAddress("eglDupNativeFenceFDANDROID"));
    auto destroy = reinterpret_cast<DestroySync>(eglGetProcAddress("eglDestroySyncKHR"));
    const EGLDisplay egl = static_cast<EGLDisplay>(egl_display_);
    if (create && duplicate && destroy &&
        HasExtension(eglQueryString(egl, EGL_EXTENSIONS), "EGL_ANDROID_native_fence_sync")) {
      const EGLint attributes[] = {0x3145, -1, EGL_NONE};
      EGLSyncKHR sync = create(egl, 0x3144, attributes);
      if (sync != EGL_NO_SYNC_KHR) {
        glFlush();
        input_fence = duplicate(egl, sync);
        destroy(egl, sync);
      }
    }
  }
  if (input_fence < 0) glFinish();
  const GLenum present_error = glGetError();""")
    replace(renderer, "  if (present_error != GL_NO_ERROR) {\n",
            "  if (present_error != GL_NO_ERROR) {\n    if (input_fence >= 0) close(input_fence);\n")
    replace(renderer, "  const unsigned int index = next_buffer_;\n", """  glFlush();
  if (gr_drm_wait_present() != 0) return false;
  const unsigned int index = next_buffer_;
""")
    replace(renderer, "  if (gr_drm_present(scanouts_[index]) != 0)\n    return false;",
            """  const int present_result = gr_drm_present_fenced(scanouts_[index], input_fence);
  if (input_fence >= 0) close(input_fence);
  if (present_result != 0) return false;
  static bool initial_panel_frame = true;
  if (initial_panel_frame) {
    if (gr_drm_wait_present() != 0) return false;
    initial_panel_frame = false;
    __android_log_print(ANDROID_LOG_INFO, kLogTag,
                        "native GPU initial frame completed; fenced present pipeline active");
  }""")
    replace(renderer, "void GpuRenderer::Shutdown() {\n  ready_ = false;\n",
            "void GpuRenderer::Shutdown() {\n  ready_ = false;\n  if (gr_drm_wait_present() != 0) return;\n")
    replace(renderer, "    if (driver_initialized_)\n      lv_opengles_deinit();",
            "    if (glFinish != nullptr) glFinish();\n    if (driver_initialized_)\n      lv_opengles_deinit();")
    for path, text in pending.items():
        if text != original[path]:
            path.write_text(text, encoding="utf-8", newline="\n")
    shutil.copyfile(Path(__file__).with_name("gpu_present_fence.hpp"), drm.with_name("gpu_present_fence.hpp"))


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
