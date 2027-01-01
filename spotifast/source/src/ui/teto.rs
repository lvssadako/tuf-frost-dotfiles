//! Local artwork for the main window. Nothing is composited over text or covers.
mod layout;

use egui::{Color32, ColorImage, Context, Rect, TextureHandle, TextureOptions, Ui, pos2};
use std::{thread, time::Duration};

struct Scene {
    name: &'static str,
    bytes: &'static [u8],
    focus: [f32; 2],
}

const SCENES: [Scene; 13] = [
    Scene { name: "Estudio · 0401", bytes: include_bytes!("../../assets/teto/Estudio.png"), focus: [0.755, 0.41] },
    Scene { name: "Tokio bajo la lluvia", bytes: include_bytes!("../../assets/teto/Tokio.png"), focus: [0.74, 0.335] },
    Scene { name: "Luna carmesí", bytes: include_bytes!("../../assets/teto/Luna.jpg"), focus: [0.404, 0.45] },
    Scene { name: "Atardecer", bytes: include_bytes!("../../assets/teto/Atardecer.png"), focus: [0.50, 0.46] },
    Scene { name: "Miku · Coast", bytes: include_bytes!("../../assets/frost/miku.webp"), focus: [0.33, 0.33] },
    Scene { name: "Miku · Record store", bytes: include_bytes!("../../assets/frost/miku-2.webp"), focus: [0.7, 0.33] },
    Scene { name: "Miku · Hydrangeas", bytes: include_bytes!("../../assets/frost/miku-3.webp"), focus: [0.66, 0.33] },
    Scene { name: "Asuka · Dusk", bytes: include_bytes!("../../assets/frost/asuka.webp"), focus: [0.32, 0.33] },
    Scene { name: "Asuka · Last train", bytes: include_bytes!("../../assets/frost/asuka-2.webp"), focus: [0.69, 0.33] },
    Scene { name: "Asuka · Reading", bytes: include_bytes!("../../assets/frost/asuka-3.webp"), focus: [0.35, 0.33] },
    Scene { name: "Rei · Snowfall", bytes: include_bytes!("../../assets/frost/rei.webp"), focus: [0.26, 0.33] },
    Scene { name: "Rei · Aquarium", bytes: include_bytes!("../../assets/frost/rei-2.webp"), focus: [0.78, 0.33] },
    Scene { name: "Rei · Meadow", bytes: include_bytes!("../../assets/frost/rei-3.webp"), focus: [0.61, 0.33] },
];

#[cfg(test)]
pub(super) fn choices() -> impl Iterator<Item = (u8, &'static str)> {
    std::iter::once((0, "Sin fondo")).chain(
        SCENES.iter().enumerate().map(|(i,s)| ((i + 1) as u8, s.name))
    )
}

fn scene(id: u8) -> Option<&'static Scene> {
    SCENES.get(usize::from(id.checked_sub(1)?))
}

struct Decoded {
    sharp: ColorImage,
    soft: ColorImage,
}

fn pixels(img: &image::DynamicImage) -> ColorImage {
    let rgba = img.to_rgba8();
    ColorImage::from_rgba_unmultiplied([rgba.width() as usize, rgba.height() as usize], rgba.as_raw())
}

fn decode(id: u8) -> Option<Decoded> {
    // Only compile-time, local assets. Never decode remote album art here.
    let raw = image::load_from_memory(scene(id)?.bytes).ok()?;
    let bounded = if raw.width() > 2048 || raw.height() > 2048 {
        raw.thumbnail(2048, 2048)
    } else {
        raw
    };
    // A small Gaussian blur, enlarged by the linear sampler, gives a soft
    // backing to the library and transport regardless of their current size.
    let soft = bounded.thumbnail(448, 448).blur(5.0);
    Some(Decoded { sharp: pixels(&bounded), soft: pixels(&soft) })
}

struct Pair {
    id: u8,
    size: [f32; 2],
    sharp: TextureHandle,
    soft: TextureHandle,
}

type Job = (u8, thread::JoinHandle<Option<Decoded>>);

#[derive(Default)]
pub(crate) struct Backdrop {
    watcher: Option<std::sync::mpsc::Receiver<u8>>,
    pub(crate) pending_mode: Option<u8>,
    pub(crate) mode: u8,
    textures: Option<Pair>,
    job: Option<Job>,
    failed: Option<u8>,
    region: Option<(Rect, Rect)>,
    intensity: u8,
    glass: u8,
    dark: bool,
}

impl Backdrop {
    // Watch only the Lucid theme name, never wallpapers or user media.
    pub(crate) fn poll_mode(&mut self, ctx: &Context) {
        if cfg!(test) { return; }
        if self.watcher.is_none() {
            let Some(home) = std::env::var_os("HOME") else { return };
            let file = std::path::PathBuf::from(home).join(".cache/current_theme");
            let (tx, rx) = std::sync::mpsc::channel();
            let wake = ctx.clone();
            self.watcher = Some(rx);
            let _ = thread::Builder::new().name("frost-mode".into()).spawn(move || {
                let mut last = u8::MAX;
                loop {
                    if let Ok(name) = std::fs::read_to_string(&file) {
                        let mode = match name.trim() {
                            "tuf-kasane-teto" => 1,
                            "tuf-miku" => 2,
                            "tuf-asuka" => 3,
                            "tuf-rei" => 4,
                            "" => last,
                            _ => 0,
                        };
                        if last != mode {
                            if tx.send(mode).is_err() { break; }
                            last = mode;
                            wake.request_repaint();
                        }
                    }
                    thread::sleep(Duration::from_millis(950));
                }
            });
        }
        if let Some(mode) = self.watcher.as_ref().and_then(|r| r.try_iter().last()) {
            self.pending_mode = Some(mode);
            self.mode = mode;
        }
    }

    pub(crate) fn scene_id(&self, choice: u8) -> u8 {
        if choice == 0 || self.mode == 0 { return 0 }
        if self.mode == 1 { return choice.min(4) }
        5 + 3 * (self.mode - 2) + ((choice - 1) % 3)
    }

    pub(crate) fn scenes(&self) -> Vec<(u8, &'static str)> {
        let mut out = vec![(0, "Off")];
        for n in 1..=if self.mode == 1 { 4 } else { 3 } {
            if let Some(item) = scene(self.scene_id(n)) { out.push((n, item.name)); }
        }
        out
    }

    pub(super) fn ready(&self) -> bool {
        self.region.is_some()
    }

    pub(super) fn failed(&self, id: u8) -> bool {
        self.failed == Some(id)
    }

    fn upload(&mut self, ctx: &Context, id: u8, data: Decoded) {
        let [w,h] = data.sharp.resolution();
        self.textures = Some(Pair {
            id, size: [w as f32, h as f32],
            sharp: ctx.load_texture("teto-image", data.sharp, TextureOptions::LINEAR),
            soft: ctx.load_texture("teto-glass", data.soft, TextureOptions::LINEAR),
        });
    }

    // Called once before laying out the main panels. Only one decode can
    // be in flight; a late frame for another scene is discarded.
    pub(super) fn prepare(&mut self, ui: &Ui, id: u8, intensity: u8, glass: u8, dark: bool) {
        self.region = None;
        let ctx = ui.ctx();
        if self.job.as_ref().is_some_and(|(_, t)| t.is_finished())
            && let Some((done, worker)) = self.job.take()
        {
            let result = worker.join().ok().flatten();
            if done == id {
                if let Some(data) = result {
                    self.upload(ctx, id, data);
                } else {
                    self.failed = Some(id);
                }
            }
        }
        if self.failed != Some(id) { self.failed = None; }
        let Some(scene) = scene(id) else {
            self.textures = None;
            return;
        };
        if self.failed.is_some() { return; }
        if let Some(tex) = &self.textures && tex.id == id {
            let rect = ui.max_rect();
            let [l,t,r,b] = layout::crop(tex.size, [rect.width(),rect.height()], scene.focus);
            self.region = Some((rect, Rect::from_min_max(pos2(l,t),pos2(r,b))));
            self.intensity = intensity.min(100);
            self.glass = glass.min(100);
            self.dark = dark;
            if self.job.is_some() { ctx.request_repaint_after(Duration::from_millis(40)); }
            return;
        }
        if self.job.is_none() {
            match thread::Builder::new().name("teto-art".into()).spawn(move || decode(id)) {
                Ok(worker) => self.job = Some((id,worker)),
                Err(_) => { self.failed = Some(id); return; }
            }
        }
        ctx.request_repaint_after(Duration::from_millis(32));
    }

    // Each clipped draw uses the same source coordinates across panel seams.
    // Existing opaque fills are still the fallback and the base of the glass.
    pub(super) fn paint(&self, ui: &Ui, area: Rect, panel: bool) {
        let (Some((root, uv)), Some(tex)) = (self.region, &self.textures) else { return; };
        let alpha = layout::opacity(self.intensity, panel, self.dark);
        if alpha <= 0.0 { return; }
        let soft = f32::from(self.glass) / 100.0 * if panel { 1.0 } else { 0.32 };
        let painter = ui.painter().with_clip_rect(area.intersect(root));
        // Source-over with a constant total opacity for all positions of the dial.
        let blur_alpha = alpha * soft;
        let image_alpha = (alpha - blur_alpha) / (1.0 - blur_alpha);
        for (handle, strength) in [(&tex.sharp, image_alpha), (&tex.soft, blur_alpha)] {
            if strength > 0.0 {
                painter.image(handle.id(), root, uv, Color32::WHITE.gamma_multiply(strength));
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn frost_profiles() {
        let mut b = Backdrop::default();
        for (mode,first) in [0,1,5,8,11].into_iter().enumerate() {
            b.mode=mode as u8;
            assert_eq!(b.scene_id(0),0);
            assert_eq!(b.scene_id(1),first);
            for (n,_) in b.scenes().into_iter().skip(1) {
                assert!(scene(b.scene_id(n)).is_some());
            }
        }
    }
    #[test]
    fn teto_images_decode_and_fit() {
        assert!(decode(0).is_none() && decode(255).is_none());
        for (id, _) in choices().skip(1) {
            let pair = decode(id).expect("bundled wallpaper");
            assert!(pair.sharp.resolution().iter().all(|n| *n > 0 && *n <= 2048));
            assert!(pair.soft.resolution().iter().all(|n| *n > 0 && *n <= 448));
        }
    }
    #[test]
    fn teto_old_settings_and_save() {
        let mut prefs: crate::settings::Settings = serde_json::from_str("{}").unwrap();
        assert_eq!(prefs.teto_scene, 1);
        prefs.teto_scene = 0;
        prefs.teto_intensity = 44;
        prefs.teto_glass = 85;
        let data = serde_json::to_string(&prefs).unwrap();
        let back: crate::settings::Settings = serde_json::from_str(&data).unwrap();
        assert_eq!((back.teto_scene, back.teto_intensity, back.teto_glass), (0,44,85));
    }
}
