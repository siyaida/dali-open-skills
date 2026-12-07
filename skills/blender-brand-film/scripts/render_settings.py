"""Render settings shared by look-dev stills, the preview, the animatic and the final farm render.

Checked against the Blender 5.3 Python API (Dec 2026); written to also run on 4.2 LTS and later.
"""
import bpy
import film


def set_engine(sc, engine="CYCLES"):
    """'CYCLES' or 'EEVEE'. Eevee's id is 'BLENDER_EEVEE' in 5.x and 'BLENDER_EEVEE_NEXT' in 4.2-4.5."""
    if engine.upper() == "CYCLES":
        sc.render.engine = 'CYCLES'
        return 'CYCLES'
    for eid in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = eid
            return eid
        except TypeError:
            continue
    raise RuntimeError("no Eevee engine in this Blender build")


def apply(sc, samples=96, scale=100, noise=0.02, engine="CYCLES", view=None):
    view = view or getattr(film, "VIEW_TRANSFORM", "AgX")
    r = sc.render
    used = set_engine(sc, engine)
    r.resolution_x, r.resolution_y = film.RES
    r.resolution_percentage = scale
    r.fps = film.FPS
    try:
        r.image_settings.media_type = 'IMAGE'       # Blender 5.0+: set media type before file format
    except (AttributeError, TypeError):
        pass
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16' if scale >= 100 else '8'
    r.image_settings.compression = 15
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.4
    r.motion_blur_position = 'START'       # shutter opens on the frame: with held keys at cuts, nothing smears across a cut
    r.use_persistent_data = True
    r.film_transparent = False
    if used == 'CYCLES':
        c = sc.cycles
        c.samples = samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = noise
        c.adaptive_min_samples = min(16, samples)
        c.use_denoising = True
        c.denoiser = 'OPENIMAGEDENOISE'      # 'OPTIX' also works on NVIDIA; OIDN runs everywhere
        for k, v in (("denoising_use_gpu", True), ("denoising_input_passes", 'RGB_ALBEDO_NORMAL'), ("denoising_prefilter", 'ACCURATE')):
            try:
                setattr(c, k, v)
            except (AttributeError, TypeError):
                pass
        c.max_bounces = 6
        c.diffuse_bounces = 3
        c.glossy_bounces = 4
        c.transmission_bounces = 2
        c.transparent_max_bounces = 4
        c.sample_clamp_indirect = 6.0
        c.caustics_reflective = False
        c.caustics_refractive = False
        c.filter_width = 1.5
        c.seed = 0
        c.use_animated_seed = False        # fixed noise pattern + denoise = less flicker on held shots
    else:
        try:
            sc.eevee.taa_render_samples = max(16, samples)
        except AttributeError:
            pass
    vs = sc.view_settings
    vs.view_transform = view               # 'Standard' when the film's point is the brand's exact colours
    if view == "AgX":
        for look in ("AgX - Medium High Contrast", "AgX - Base Contrast"):
            try:
                vs.look = look
                break
            except TypeError:
                continue
    vs.exposure = 0.0


def use_gpu(prefer=("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI")):
    """Enable every GPU Cycles can see (NVIDIA, AMD, Apple, Intel). Returns the device type used, or 'CPU'."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in prefer:
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
        except (TypeError, ValueError, AttributeError):
            continue
        gpus = [d for d in prefs.devices if d.type == t]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == t
            bpy.context.scene.cycles.device = 'GPU'
            print("cycles device:", t, [d.name for d in gpus], flush=True)
            return t
    bpy.context.scene.cycles.device = 'CPU'
    print("cycles device: CPU (no supported GPU found)", flush=True)
    return 'CPU'
